# Project Memory Ledger

A lightweight Claude Code skill for long-running software projects.

It gives Claude Code a local, Markdown-based project memory ledger with index-guided retrieval, module-scoped memory, session handoffs, and optional hooks for context injection and capture.

## Why

Large development projects fail with agent memory in three common ways:

1. One giant `CLAUDE.md` grows until it becomes expensive and stale.
2. Raw chat history is saved but never compiled into reusable knowledge.
3. Agents reload too much context instead of routing to only the relevant module.

Project Memory Ledger uses a small `INDEX.md` as the router, then stores durable knowledge in bounded module files.

## Install as a Claude Code Skill

```bash
git clone git@github.com:bigpo/project-memory-ledger.git ~/.claude/skills/project-memory-ledger
```

Or from a local checkout:

```bash
python scripts/install.py --skill
```

## Initialize a Project

From a repository root:

```bash
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py init
```

This creates:

```text
.claude/memory/
  INDEX.md
  modules/
  sessions/
  decisions/
  archive/
  TODO.md
```

## Core Workflow

At the start of substantial work, Claude Code should:

1. Read `.claude/memory/INDEX.md` if it exists.
2. Load only the relevant module files under `.claude/memory/modules/`.
3. Avoid reading all sessions unless the index and modules are insufficient.

At the end of substantial work, Claude Code should:

1. Save a session handoff under `.claude/memory/sessions/YYYY-MM-DD/`.
2. Promote durable facts into module files.
3. Update `INDEX.md` as the routing layer.
4. Write ADRs for durable architecture/product decisions.

## Helper Commands

```bash
# Create memory layout
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py init

# Show memory status
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py status

# Search memory
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py search "auth persistence"

# Create a module memory file
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py new-module auth

# Create a session handoff template
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py new-session "auth refactor"
```

## Optional Claude Code Hooks

The hooks are intentionally conservative and fail open. They never block Claude Code if memory files are missing or malformed.

Install hook examples into a project:

```bash
python ~/.claude/skills/project-memory-ledger/scripts/install.py --project . --hooks local
```

This writes `.claude/settings.local.json` by default so the hooks are personal and not committed unless you choose otherwise.

### Hook Behavior

- `SessionStart`: injects compact memory context from `INDEX.md`, `TODO.md`, and the latest session handoff.
- `UserPromptSubmit`: keyword-searches `.claude/memory/` using the submitted prompt and surfaces only small matching snippets.
- `PreCompact`: captures a timestamped handoff from hook metadata and transcript tail when available.
- `Stop`: captures at most one throttled checkpoint per project interval. Default throttle is 20 minutes.

Set this to capture every Stop event:

```bash
export PROJECT_MEMORY_LEDGER_CAPTURE_STOP=always
```

Set throttle minutes:

```bash
export PROJECT_MEMORY_LEDGER_STOP_THROTTLE_MINUTES=30
```

## Example Hook Settings

See `examples/settings.local.json`.

## Design Principles

- Local-first Markdown.
- No database required.
- No embeddings required for v1.
- Durable facts over noisy activity logs.
- Index-guided retrieval over full-history loading.
- Module-scoped memory for monorepos and long-term projects.
- Explicit ADRs for decisions that constrain future implementation.

## Prior Art

This project is inspired by patterns seen in:

- `coleam00/claude-memory-compiler`
- `davegoldblatt/total-recall`
- `blader/napkin`
- `hudrazine/claude-code-memory-bank`
- `HelloRuru/claude-memory-engine`
- `yoloshii/ClawMem`

The first version deliberately stays lighter than RAG/MCP systems. Add a compiler layer only after the ledger proves useful in real projects.

## Safety

Do not store secrets in memory files. The hooks redact common API key and token patterns before writing transcript snippets.

## License

MIT
