#!/usr/bin/env python3
"""Project Memory Ledger helper for Claude Code.

Local, dependency-free helper for .claude/memory markdown ledgers.
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
TEMPLATES = SKILL_DIR / "templates"
MEMORY_DIR = Path(".claude") / "memory"


def today() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d")


def now_hm() -> str:
    return dt.datetime.now().strftime("%H%M")


def slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:60] or "session"


def copy_template(name: str, dest: Path, replacements: dict[str, str] | None = None) -> None:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    replacements = replacements or {}
    for k, v in replacements.items():
        text = text.replace(k, v)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        dest.write_text(text, encoding="utf-8")


def init(args: argparse.Namespace) -> None:
    for sub in ["modules", "sessions", "decisions", "archive"]:
        (MEMORY_DIR / sub).mkdir(parents=True, exist_ok=True)
    copy_template("INDEX.md", MEMORY_DIR / "INDEX.md", {"<project-name>": Path.cwd().name, "YYYY-MM-DD": today()})
    todo = MEMORY_DIR / "TODO.md"
    if not todo.exists():
        todo.write_text("# Project Memory TODO\n\n- [ ] Add durable open loops here.\n", encoding="utf-8")
    print(f"initialized: {MEMORY_DIR.resolve()}")


def status(args: argparse.Namespace) -> None:
    if not MEMORY_DIR.exists():
        print("memory: missing (.claude/memory). run: project_memory.py init")
        return
    files = sorted(p for p in MEMORY_DIR.rglob("*.md") if p.is_file())
    print(f"memory: {MEMORY_DIR.resolve()}")
    print(f"files: {len(files)}")
    for folder in ["modules", "sessions", "decisions", "archive"]:
        count = len(list((MEMORY_DIR / folder).rglob("*.md"))) if (MEMORY_DIR / folder).exists() else 0
        print(f"{folder}: {count}")
    index = MEMORY_DIR / "INDEX.md"
    if index.exists():
        lines = index.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"INDEX.md lines: {len(lines)}")


def iter_md_files():
    if not MEMORY_DIR.exists():
        return []
    return sorted(p for p in MEMORY_DIR.rglob("*.md") if p.is_file())


def search(args: argparse.Namespace) -> None:
    query = " ".join(args.terms).strip()
    if not query:
        raise SystemExit("search requires query terms")
    terms = [t.lower() for t in re.findall(r"[\w\u4e00-\u9fff]+", query)]
    results = []
    for p in iter_md_files():
        rel = p.relative_to(MEMORY_DIR)
        text = p.read_text(encoding="utf-8", errors="replace")
        lower = text.lower()
        score = sum(lower.count(t) for t in terms) + sum(str(rel).lower().count(t) * 3 for t in terms)
        if score:
            # collect first few matching lines
            hits = []
            for i, line in enumerate(text.splitlines(), 1):
                ll = line.lower()
                if any(t in ll for t in terms):
                    hits.append(f"{i}: {line[:180]}")
                if len(hits) >= 3:
                    break
            results.append((score, rel, hits))
    for score, rel, hits in sorted(results, reverse=True)[: args.limit]:
        print(f"\n## {rel}  score={score}")
        for h in hits:
            print(h)
    if not results:
        print("no matches")


def new_module(args: argparse.Namespace) -> None:
    name = slugify(args.name)
    dest = MEMORY_DIR / "modules" / f"{name}.md"
    copy_template("MODULE.md", dest, {"<module-name>": name, "YYYY-MM-DD": today()})
    print(dest)


def new_session(args: argparse.Namespace) -> None:
    slug = slugify(args.topic)
    dest = MEMORY_DIR / "sessions" / today() / f"{now_hm()}-{slug}.md"
    copy_template("SESSION.md", dest, {"<topic>": args.topic, "YYYY-MM-DD HH:MM": dt.datetime.now().strftime("%Y-%m-%d %H:%M")})
    print(dest)


def main() -> None:
    parser = argparse.ArgumentParser(description="Project Memory Ledger helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="create .claude/memory layout")
    p.set_defaults(func=init)

    p = sub.add_parser("status", help="summarize memory files")
    p.set_defaults(func=status)

    p = sub.add_parser("search", help="keyword search memory files")
    p.add_argument("terms", nargs="+")
    p.add_argument("--limit", type=int, default=10)
    p.set_defaults(func=search)

    p = sub.add_parser("new-module", help="create a module memory file from template")
    p.add_argument("name")
    p.set_defaults(func=new_module)

    p = sub.add_parser("new-session", help="create a session handoff from template")
    p.add_argument("topic")
    p.set_defaults(func=new_session)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
