#!/usr/bin/env python3
"""Shared helpers for Project Memory Ledger hooks."""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

MAX_FILE_CHARS = int(os.getenv("PROJECT_MEMORY_LEDGER_MAX_FILE_CHARS", "12000"))
DEFAULT_INDEX_CHARS = int(os.getenv("PROJECT_MEMORY_LEDGER_INDEX_CHARS", "6000"))
DEFAULT_SNIPPET_CHARS = int(os.getenv("PROJECT_MEMORY_LEDGER_SNIPPET_CHARS", "1200"))

SECRET_PATTERNS = [
    (re.compile(r"(?i)(api[_-]?key|secret|token|password|passwd|authorization)\s*[:=]\s*['\"]?[^'\"\s]{8,}"), r"\1=<REDACTED>"),
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "sk-<REDACTED>"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"), "gh<REDACTED>"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}"), "xox-<REDACTED>"),
]


def read_hook_input() -> dict[str, Any]:
    raw = ""
    try:
        if not sys.stdin.isatty():
            raw = sys.stdin.read()
    except Exception:
        raw = ""
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {"raw": raw}
    except Exception:
        return {"raw": raw}


def project_dir(data: dict[str, Any] | None = None) -> Path:
    data = data or {}
    candidates = [
        data.get("cwd"),
        data.get("project_dir"),
        data.get("workspace"),
        os.getenv("CLAUDE_PROJECT_DIR"),
        os.getcwd(),
        os.getenv("PWD"),
    ]
    for c in candidates:
        if c:
            try:
                return Path(str(c)).expanduser().resolve()
            except Exception:
                pass
    return Path.cwd().resolve()


def memory_dir(root: Path) -> Path:
    return root / ".claude" / "memory"


def safe_read(path: Path, limit: int = MAX_FILE_CHARS) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""
    text = redact(text)
    if len(text) > limit:
        return text[:limit] + f"\n\n<!-- truncated at {limit} chars -->\n"
    return text


def redact(text: str) -> str:
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text


def markdown_section(title: str, body: str) -> str:
    body = body.strip()
    if not body:
        return ""
    return f"## {title}\n\n{body}\n"


def latest_markdown(root: Path, subdir: str) -> Path | None:
    base = memory_dir(root) / subdir
    if not base.exists():
        return None
    files = [p for p in base.rglob("*.md") if p.is_file()]
    if not files:
        return None
    return max(files, key=lambda p: p.stat().st_mtime)


def extract_prompt(data: dict[str, Any]) -> str:
    for key in ["prompt", "user_prompt", "message", "input", "raw"]:
        value = data.get(key)
        if isinstance(value, str) and value.strip():
            return value
    # Some hook payloads nest messages.
    for key in ["messages", "transcript"]:
        value = data.get(key)
        if isinstance(value, list):
            chunks: list[str] = []
            for item in value[-5:]:
                if isinstance(item, dict):
                    content = item.get("content") or item.get("text")
                    if isinstance(content, str):
                        chunks.append(content)
            if chunks:
                return "\n".join(chunks)
    return ""


def tokenize(query: str) -> list[str]:
    return [t.lower() for t in re.findall(r"[\w\u4e00-\u9fff]{2,}", query)][:20]


def search_memory(root: Path, query: str, limit: int = 5) -> list[tuple[int, Path, list[str]]]:
    base = memory_dir(root)
    if not base.exists():
        return []
    terms = tokenize(query)
    if not terms:
        return []
    results: list[tuple[int, Path, list[str]]] = []
    for path in sorted(base.rglob("*.md")):
        if not path.is_file():
            continue
        text = safe_read(path, limit=MAX_FILE_CHARS)
        lower = text.lower()
        rel = path.relative_to(base)
        rel_lower = str(rel).lower()
        score = sum(lower.count(t) for t in terms) + sum(rel_lower.count(t) * 4 for t in terms)
        if score <= 0:
            continue
        hits: list[str] = []
        for i, line in enumerate(text.splitlines(), 1):
            ll = line.lower()
            if any(t in ll for t in terms):
                hits.append(f"{rel}:{i}: {line[:220]}")
            if len(hits) >= 3:
                break
        results.append((score, path, hits))
    return sorted(results, key=lambda x: x[0], reverse=True)[:limit]


def transcript_path(data: dict[str, Any]) -> Path | None:
    for key in ["transcript_path", "transcriptPath", "session_path", "conversation_path"]:
        value = data.get(key)
        if value:
            p = Path(str(value)).expanduser()
            if p.exists():
                return p
    return None


def extract_transcript_tail(path: Path, max_lines: int = 80, max_chars: int = 10000) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-max_lines:]
    except Exception:
        return ""
    snippets: list[str] = []
    for line in lines:
        try:
            obj = json.loads(line)
        except Exception:
            continue
        role = obj.get("type") or obj.get("role") or "event"
        msg = obj.get("message") or obj.get("content") or obj.get("text")
        text = ""
        if isinstance(msg, str):
            text = msg
        elif isinstance(msg, dict):
            content = msg.get("content")
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                parts = []
                for part in content:
                    if isinstance(part, dict) and isinstance(part.get("text"), str):
                        parts.append(part["text"])
                text = "\n".join(parts)
        if text.strip():
            snippets.append(f"### {role}\n\n{text.strip()[:1200]}")
    out = redact("\n\n".join(snippets))
    if len(out) > max_chars:
        out = out[-max_chars:]
    return out


def now() -> dt.datetime:
    return dt.datetime.now()


def today() -> str:
    return now().strftime("%Y-%m-%d")


def hm() -> str:
    return now().strftime("%H%M")


def slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s[:60] or "session"
