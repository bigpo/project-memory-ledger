#!/usr/bin/env python3
"""Validate Project Memory Ledger repository."""
from __future__ import annotations

import json
import py_compile
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def check_skill() -> None:
    content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert content.startswith("---\n"), "SKILL.md must start with YAML frontmatter"
    end = content.find("\n---\n", 4)
    assert end != -1, "SKILL.md frontmatter must close"
    fm = yaml.safe_load(content[4:end])
    assert isinstance(fm, dict), "frontmatter must be mapping"
    assert fm.get("name") == "project-memory-ledger"
    assert fm.get("description") and len(fm["description"]) <= 1024
    assert content[end + 5 :].strip(), "SKILL.md body must not be empty"


def check_files() -> None:
    required = [
        "README.md",
        "LICENSE",
        "SKILL.md",
        "templates/INDEX.md",
        "templates/MODULE.md",
        "templates/SESSION.md",
        "templates/ADR.md",
        "scripts/project_memory.py",
        "scripts/install.py",
        "scripts/hooks/hook_common.py",
        "scripts/hooks/session_start.py",
        "scripts/hooks/user_prompt_submit.py",
        "scripts/hooks/capture_session.py",
        "examples/settings.local.json",
    ]
    for rel in required:
        assert (ROOT / rel).exists(), rel


def check_python() -> None:
    for path in (ROOT / "scripts").rglob("*.py"):
        py_compile.compile(str(path), doraise=True)


def run(cmd: list[str], cwd: Path) -> str:
    return subprocess.check_output(cmd, cwd=str(cwd), text=True, stderr=subprocess.STDOUT)


def check_cli_and_hooks() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        run(["python3", str(ROOT / "scripts" / "project_memory.py"), "init"], root)
        assert (root / ".claude" / "memory" / "INDEX.md").exists()
        run(["python3", str(ROOT / "scripts" / "project_memory.py"), "new-module", "auth"], root)
        search = run(["python3", str(ROOT / "scripts" / "project_memory.py"), "search", "auth"], root)
        assert "modules/auth.md" in search

        session_context = run(["python3", str(ROOT / "scripts" / "hooks" / "session_start.py")], root)
        assert "Project Memory Ledger Context" in session_context

        payload = json.dumps({"prompt": "continue auth persistence work", "cwd": str(root)})
        proc = subprocess.run(
            ["python3", str(ROOT / "scripts" / "hooks" / "user_prompt_submit.py")],
            input=payload,
            cwd=str(root),
            text=True,
            capture_output=True,
            check=True,
        )
        assert "Project Memory Ledger" in proc.stdout or proc.stdout == ""

        proc = subprocess.run(
            ["python3", str(ROOT / "scripts" / "hooks" / "capture_session.py"), "--event", "PreCompact"],
            input=payload,
            cwd=str(root),
            text=True,
            capture_output=True,
            check=True,
        )
        assert "saved checkpoint" in proc.stdout
        assert list((root / ".claude" / "memory" / "sessions").rglob("*.md"))


def check_settings_json() -> None:
    json.loads((ROOT / "examples" / "settings.local.json").read_text(encoding="utf-8"))


def check_no_obvious_secrets() -> None:
    patterns = [
        re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
        re.compile(r"sk-[A-Za-z0-9_-]{24,}"),
        re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{12,}"),
    ]
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or path.is_dir() or path.suffix in {".pyc"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in patterns:
            assert not pat.search(text), f"possible secret in {path}"


def main() -> None:
    check_skill()
    check_files()
    check_python()
    check_settings_json()
    check_cli_and_hooks()
    check_no_obvious_secrets()
    print("VALID")


if __name__ == "__main__":
    main()
