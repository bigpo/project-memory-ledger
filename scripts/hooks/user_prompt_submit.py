#!/usr/bin/env python3
"""Claude Code UserPromptSubmit hook: surface relevant project memory snippets."""
from __future__ import annotations

from hook_common import extract_prompt, memory_dir, project_dir, read_hook_input, search_memory


def main() -> None:
    data = read_hook_input()
    root = project_dir(data)
    if not memory_dir(root).exists():
        return
    prompt = extract_prompt(data)
    if not prompt.strip():
        return

    results = search_memory(root, prompt, limit=5)
    if not results:
        return

    print("# Project Memory Ledger: Relevant Snippets\n")
    print("These snippets are retrieval hints from local project memory. Verify against code before making changes.\n")
    for score, path, hits in results:
        rel = path.relative_to(memory_dir(root))
        print(f"## `{rel}` score={score}\n")
        for hit in hits:
            print(f"- {hit}")
        print()


if __name__ == "__main__":
    main()
