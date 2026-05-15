#!/usr/bin/env python3
"""Install Project Memory Ledger skill and optional Claude Code hooks."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SKILL_DIR = Path.home() / ".claude" / "skills" / "project-memory-ledger"


def copy_skill(dest: Path) -> None:
    dest = dest.expanduser().resolve()
    if ROOT.resolve() == dest:
        print(f"skill already at {dest}")
        return
    if dest.exists():
        backup = dest.with_name(dest.name + ".backup")
        if backup.exists():
            shutil.rmtree(backup)
        shutil.move(str(dest), str(backup))
        print(f"backed up existing skill to {backup}")
    ignore = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store")
    shutil.copytree(ROOT, dest, ignore=ignore)
    print(f"installed skill to {dest}")


def hook_command(script: str, event: str | None = None, skill_dir: Path = DEFAULT_SKILL_DIR) -> str:
    path = skill_dir.expanduser() / "scripts" / "hooks" / script
    cmd = f"python {path}"
    if event:
        cmd += f" --event {event}"
    return cmd


def hook_entry(command: str) -> dict[str, Any]:
    return {"hooks": [{"type": "command", "command": command}]}


def desired_hooks(skill_dir: Path) -> dict[str, list[dict[str, Any]]]:
    return {
        "SessionStart": [hook_entry(hook_command("session_start.py", skill_dir=skill_dir))],
        "UserPromptSubmit": [hook_entry(hook_command("user_prompt_submit.py", skill_dir=skill_dir))],
        "PreCompact": [hook_entry(hook_command("capture_session.py", "PreCompact", skill_dir=skill_dir))],
        "Stop": [hook_entry(hook_command("capture_session.py", "Stop", skill_dir=skill_dir))],
    }


def merge_hooks(settings: dict[str, Any], hooks: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    current = settings.setdefault("hooks", {})
    for event, entries in hooks.items():
        existing = current.setdefault(event, [])
        existing_commands = {
            h.get("command")
            for entry in existing
            for h in entry.get("hooks", [])
            if isinstance(h, dict)
        }
        for entry in entries:
            cmd = entry["hooks"][0]["command"]
            if cmd not in existing_commands:
                existing.append(entry)
    return settings


def install_hooks(project: Path, scope: str, skill_dir: Path) -> None:
    project = project.expanduser().resolve()
    claude_dir = project / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    if scope == "project":
        settings_path = claude_dir / "settings.json"
    else:
        settings_path = claude_dir / "settings.local.json"

    if settings_path.exists():
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise SystemExit(f"invalid JSON in {settings_path}: {exc}")
    else:
        settings = {}

    settings = merge_hooks(settings, desired_hooks(skill_dir))
    settings_path.write_text(json.dumps(settings, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"installed hooks into {settings_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install Project Memory Ledger")
    parser.add_argument("--skill", action="store_true", help="install/copy this repo to ~/.claude/skills/project-memory-ledger")
    parser.add_argument("--skill-dir", default=str(DEFAULT_SKILL_DIR), help="Claude Code skill directory")
    parser.add_argument("--project", help="project root for hook installation")
    parser.add_argument("--hooks", choices=["local", "project"], help="install hook settings; local writes settings.local.json, project writes settings.json")
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).expanduser().resolve()
    if args.skill:
        copy_skill(skill_dir)
    if args.hooks:
        if not args.project:
            raise SystemExit("--hooks requires --project")
        install_hooks(Path(args.project), args.hooks, skill_dir)
    if not args.skill and not args.hooks:
        parser.print_help()


if __name__ == "__main__":
    main()
