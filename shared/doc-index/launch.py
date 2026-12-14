# /// script
# requires-python = ">=3.10,<3.15"
# dependencies = [
#     "markitdown[pdf,docx,pptx,xlsx,xls]==0.1.10",
#     "mcp==2.3.0",
#     "numpy==2.2.6; python_version < '3.11'",
#     "numpy==2.5.5; python_version >= '3.12'",
#     "numpy==2.3.5; python_version == '3.11'",
#     "onnxruntime==1.23.2; python_version < '3.11'",
#     "onnxruntime==1.32.0; python_version >= '3.11'",
#     "snowballstemmer==3.2.1",
#     "sqlite-vec==0.1.9",
#     "tokenizers==0.23.3",
# ]
# ///
"""Start the local document index (MCP over stdio). The plugin's .mcp.json runs:

    uv run --script --frozen --managed-python --quiet <plugin>/connector/launch.py --name <plugin> --notes memory/<plugin>

uv installs the pinned packages from launch.py.lock into its own cache (never into the plugin folder)
and, with --managed-python, uses a Python it manages (3.10 to 3.14), downloading one if needed.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from gvs_doc_index.server import serve  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Local document index (MCP stdio)")
    ap.add_argument("--name", required=True, help="plugin name, for example librarian")
    ap.add_argument("--notes", required=True, help="notes folder inside the working folder, for example memory/librarian")
    ap.add_argument("--db", default="library.sqlite", help="index file name inside the notes folder")
    ap.add_argument("--catalog", default="index.md", help="notes file that lists the documents, or 'none'")
    ap.add_argument("--ledger", action="store_true", help="also offer the approvals ledger tools")
    a = ap.parse_args()
    serve(a.name, a.notes, plugin_root=HERE.parent, db_name=a.db,
          catalog_name=None if a.catalog.lower() == "none" else a.catalog, ledger=a.ledger)
