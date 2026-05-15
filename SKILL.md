---
name: project-memory-ledger
description: >
  Use this skill at the start, during, and end of substantial long-running software development work when project continuity, memory, session handoff, architectural decisions, module context, or token reduction matters. It maintains a local Markdown memory ledger under .claude/memory/ with index-guided, module-scoped retrieval so Claude Code loads only relevant long-term context instead of full histories.
---

# Project Memory Ledger

## Purpose

Maintain durable project memory for long-running development without flooding the context window.

This skill turns each repository into a local memory system:

- **Session history is saved** as append-only Markdown.
- **Durable facts are promoted** into small module files.
- **Only an index and relevant modules are loaded** for the current task.
- **Large projects are handled by module boundaries**, not one giant memory file.

The goal is not to remember everything. The goal is to preserve the context that will still matter in future sessions: architecture decisions, invariants, pitfalls, user corrections, module ownership, integration contracts, test commands, unresolved risks, and next entry points.

## Memory Layout

Use this repository-local structure:

```text
.claude/memory/
  INDEX.md                         # always read first; compact map and retrieval guide
  modules/
    <module>.md                    # durable module memory; load only when relevant
  sessions/
    YYYY-MM-DD/
      HHMM-<slug>.md               # append-only session summaries and handoffs
  decisions/
    ADR-0001-<slug>.md             # architecture / product / infra decisions
  archive/                         # stale superseded material
  TODO.md                          # optional cross-session open loops
```

Use `~/.claude/skills/project-memory-ledger/templates/` for file templates and `scripts/project_memory.py` for quick initialization/search/status when available.

## Core Rules

1. **Never load the whole memory directory by default.** Read `INDEX.md` first, then load at most 1-3 relevant module files unless the task genuinely spans more.
2. **Keep `INDEX.md` small**: target ≤ 200 lines. It is the retrieval router, not the knowledge base.
3. **Keep module files bounded**: target ≤ 300 lines each. Split large modules by bounded context: service, package, domain, feature area, or integration.
4. **Separate raw session history from compiled memory**: sessions are append-only logs; modules contain durable compiled facts.
5. **Prefer stable facts over activity logs**: save decisions, contracts, gotchas, commands, file paths, test entry points, and user preferences. Do not save noisy command output unless it is a reusable diagnostic.
6. **Mark confidence and staleness**: when uncertain, write `Status: tentative`. When superseded, move to archive or mark `Superseded by: ...`.
7. **Source matters**: reference files, commits, issues, PRs, or session logs when a memory claim is important.
8. **Respect secrets**: never store API keys, tokens, private credentials, or full `.env` values in memory files.

## Session Start Protocol

When starting substantial work in a repo:

1. Locate the repo root.
2. If `.claude/memory/INDEX.md` exists, read it first.
3. If it does not exist and the task is likely to continue across sessions, initialize the memory layout:
   ```bash
   python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py init
   ```
   If the script is unavailable, create the layout manually from the templates.
4. Determine the likely module(s) involved from the user's task and the index.
5. Load only relevant module memory, e.g.:
   ```bash
   python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py search "auth session persistence"
   ```
6. Proceed with normal code inspection and implementation.

If the current task is tiny and unrelated to long-term continuity, skip memory updates unless a durable correction or decision appears.

## During-Session Update Protocol

Update memory when one of these happens:

- The user corrects a wrong assumption or recurring behavior.
- A durable architecture/product/API decision is made.
- A module contract, invariant, or test command is discovered.
- A non-obvious debugging lesson is learned.
- Work stops with open loops that a future session must resume.
- A module's implementation direction changes.

Do **not** update memory for:

- Transient progress like "ran tests at 14:03" unless the result changes future behavior.
- Large pasted logs.
- Obvious facts already captured by code.
- Speculation not labeled as tentative.

## End-of-Session / Pre-Compact Protocol

Before ending a substantial session or when context approaches compaction:

1. Write a session handoff under `sessions/YYYY-MM-DD/HHMM-<slug>.md` with:
   - Goal
   - What changed
   - Why it changed
   - Files touched
   - Commands/tests run and results
   - Decisions made
   - Open questions / blockers
   - Next best entry point
   - Rollback or safety notes
2. Promote durable facts into the relevant `modules/*.md` files.
3. Update `INDEX.md`:
   - Recent handoff link
   - Module map changes
   - New/updated decisions
   - Known stale items
4. If an important decision was made, create or update an ADR in `decisions/`.
5. Keep the memory concise. Rewrite instead of endlessly appending when a module file gets noisy.

## Optional Claude Code Hooks

This skill ships conservative hooks under `scripts/hooks/`.

Install them into a project with:

```bash
python ~/.claude/skills/project-memory-ledger/scripts/install.py --project . --hooks local
```

Hook behavior:

- `SessionStart`: injects compact context from `INDEX.md`, `TODO.md`, and the latest handoff.
- `UserPromptSubmit`: searches local memory using the submitted prompt and surfaces small matching snippets.
- `PreCompact`: captures a checkpoint from hook metadata and transcript tail when available.
- `Stop`: captures a throttled checkpoint. Default throttle is 20 minutes to avoid noisy per-turn logs.

The hook-generated session files are raw checkpoints, not curated memory. Review and promote only durable facts into `modules/*.md` or `decisions/*.md`.

## Large Project Strategy

For monorepos or long-running projects, use module-scoped memory:

- `modules/backend-api.md`
- `modules/frontend-ui.md`
- `modules/worker-queue.md`
- `modules/auth.md`
- `modules/payments.md`
- `modules/deployment.md`
- `modules/testing.md`
- `modules/data-model.md`

Each module file should contain:

```markdown
# Module: <name>

Status: active | tentative | stale
Last updated: YYYY-MM-DD
Primary paths:
- src/...

## Purpose
...

## Current Architecture
...

## Durable Decisions
- YYYY-MM-DD: decision, reason, source

## Interfaces / Contracts
...

## Invariants / Gotchas
...

## Test & Verification Commands
...

## Open Loops
...

## Related Memory
- sessions/...
- decisions/...
```

When a task crosses multiple modules, load the index plus only the boundary docs needed for the cross-module contract. Avoid loading every file touched by the repo.

## Retrieval Heuristics

Use this order:

1. `INDEX.md` for routing.
2. Search memory filenames and headings.
3. Search memory content for task keywords.
4. Load relevant module docs.
5. If needed, load the latest session handoff linked by the index.
6. Only then inspect raw session logs.

Recommended commands:

```bash
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py status
python ~/.claude/skills/project-memory-ledger/scripts/project_memory.py search "query words"
rg -n "keyword|module|decision" .claude/memory
```

## INDEX.md Contract

`INDEX.md` must remain a compact routing document with these sections:

- Project identity
- How to use this memory
- Module map
- Recent handoffs
- Active decisions
- Open loops
- Stale / archived areas
- Search keywords

Do not paste long explanations into `INDEX.md`. Link to module files or session files instead.

## Decision / ADR Contract

Create an ADR when a decision changes future implementation choices:

```text
ADR-0001-use-local-markdown-memory.md
```

Minimum fields:

- Status: proposed | accepted | superseded
- Date
- Context
- Decision
- Consequences
- Alternatives considered
- Links to modules/sessions

## Example Workflow

User: "Continue the auth refactor from last time."

1. Read `.claude/memory/INDEX.md`.
2. Identify `modules/auth.md` and latest handoff.
3. Read only those files.
4. Inspect actual code paths listed under `Primary paths`.
5. Continue work.
6. At the end, update session handoff, `modules/auth.md`, and `INDEX.md`.

## Common Pitfalls

1. **Turning memory into a second codebase.** Memory should route and preserve decisions; code remains source of truth.
2. **Appending forever.** Compact module files by rewriting stale sections.
3. **Loading raw sessions first.** This defeats token reduction. Use sessions only after the index/module layer fails.
4. **Saving secrets.** Redact credentials and private environment values.
5. **Over-indexing tiny tasks.** If no durable value was created, do not write memory just to be busy.
6. **Letting module docs drift.** If the code contradicts memory, update memory immediately and cite the new source.

## Verification Checklist

Before finishing a substantial task:

- [ ] Session handoff saved if work spans future sessions.
- [ ] Relevant module files updated with durable changes.
- [ ] `INDEX.md` still ≤ 200 lines or at least still compact.
- [ ] No secrets or large logs were stored.
- [ ] Next entry point is clear.
- [ ] Memory claims match current code or are labeled tentative/stale.
