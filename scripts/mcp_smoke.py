#!/usr/bin/env python3
"""Start a plugin's bundled connector exactly as its .mcp.json says, and check the MCP handshake.

    python3 scripts/mcp_smoke.py plugins/librarian [WORKING_FOLDER]
    python3 scripts/mcp_smoke.py plugins/bookkeeper

Sends initialize and tools/list over stdio, then index_status, and prints the result. A connector
started with --ledger must also list the ledger tools. Standard library
only; needs `uv` on PATH (the connector's own launcher). No model API is called.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECTED = {"ingest", "search", "reindex", "index_status"}
LEDGER = {"read_document", "ledger_check", "ledger_record", "ledger_update", "ledger_query", "ledger_export_csv"}


def main(argv: list[str]) -> int:
    plugin = Path(argv[0]).resolve()
    work = argv[1] if len(argv) > 1 else tempfile.mkdtemp(prefix="mcp-smoke-")
    servers = json.loads((plugin / ".mcp.json").read_text())["mcpServers"]
    (name, cfg), = servers.items()
    args = [a.replace("${CLAUDE_PLUGIN_ROOT}", str(plugin)) for a in cfg["args"]]
    expected = EXPECTED | (LEDGER if "--ledger" in args else set())
    p = subprocess.Popen([cfg["command"], *args], cwd=work, text=True,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def rpc(msg: dict) -> dict | None:
        p.stdin.write(json.dumps(msg) + "\n")
        p.stdin.flush()
        if "id" not in msg:
            return None
        line = p.stdout.readline()
        if not line:
            raise SystemExit(f"server exited: {p.stderr.read()[-2000:]}")
        return json.loads(line)

    try:
        init = rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "mcp-smoke", "version": "1"}}})
        rpc({"jsonrpc": "2.0", "method": "notifications/initialized"})
        tools = {t["name"] for t in rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]}
        status = rpc({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                      "params": {"name": "index_status", "arguments": {"folder": work}}})
    finally:
        p.stdin.close()
        p.wait(timeout=60)
    info = init["result"]["serverInfo"]
    print(f"server {info['name']} {info['version']}; tools: {sorted(tools)}")
    print(status["result"]["content"][0]["text"][:600])
    if tools != expected or info["name"] != name:
        print(f"FAILED: expected server {name!r} with tools {sorted(expected)}")
        return 1
    print("PASSED: MCP handshake")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
