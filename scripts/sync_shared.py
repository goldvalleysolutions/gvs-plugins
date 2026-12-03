#!/usr/bin/env python3
"""Copy the shared local document index (shared/doc-index) into each plugin that bundles it.

A plugin is installed as its own folder, so it carries a copy of the connector under
`plugins/<name>/connector/`. The copy is never edited by hand: edit `shared/doc-index/`, then run

    python3 scripts/sync_shared.py          # write the copies
    python3 scripts/sync_shared.py --check  # CI: fail if any copy differs

Standard library only.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared" / "doc-index"
# Plugins that bundle the shared connector.
BUNDLES = ["librarian", "bookkeeper"]
ITEMS = ["launch.py", "launch.py.lock", "gvs_doc_index"]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def files(base: Path) -> set[str]:
    out = set()
    for item in ITEMS:
        p = base / item
        if p.is_file():
            out.add(item)
        elif p.is_dir():
            out |= {q.relative_to(base).as_posix() for q in p.rglob("*")
                    if q.is_file() and "__pycache__" not in q.parts and q.suffix != ".pyc"}
    return out


def diff(plugin: str) -> list[str]:
    dest = ROOT / "plugins" / plugin / "connector"
    want, have = files(SHARED), files(dest)
    problems = [f"missing {f}" for f in sorted(want - have)] + [f"extra {f}" for f in sorted(have - want)]
    problems += [f"differs {f}" for f in sorted(want & have) if not filecmp.cmp(SHARED / f, dest / f, shallow=False)]
    return problems


def write(plugin: str) -> None:
    dest = ROOT / "plugins" / plugin / "connector"
    dest.mkdir(parents=True, exist_ok=True)
    for item in ITEMS:
        src, dst = SHARED / item, dest / item
        if dst.is_dir():
            shutil.rmtree(dst)
        elif dst.exists():
            dst.unlink()
        if src.is_dir():
            shutil.copytree(src, dst, ignore=IGNORE)
        else:
            shutil.copy2(src, dst)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only report differences; exit 1 if any")
    a = ap.parse_args(argv)
    bad = 0
    for plugin in BUNDLES:
        if a.check:
            problems = diff(plugin)
            for p in problems:
                print(f"[FAIL] plugins/{plugin}/connector: {p}")
            bad += bool(problems)
            if not problems:
                print(f"[OK] plugins/{plugin}/connector matches shared/doc-index")
        else:
            write(plugin)
            print(f"wrote plugins/{plugin}/connector")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
