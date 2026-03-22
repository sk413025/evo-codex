# Root Governance

This root `AGENTS.md` defines governance only. It does not define the EvoX algorithm.

## Governance Rules

- Outside user-owned target code and benchmark code, do not introduce runtime code to control EvoX.
- Keep search control, strategy judgment, and state transitions inside Codex instructions and structured state/event files.
- Use `.codex/agents/` only as operator roles.
- Use `.codex/skills/` only as branch helpers.
- The canonical workspace is orchestration-only. Do not use it for speculative candidate edits.
- Every mutating subagent must run in its own git worktree under `.evox-worktrees/`.
- Every benchmarked candidate must have its own branch and one formal candidate commit before it is recorded.
- Winner integration back into the canonical workspace uses `git cherry-pick`. Do not manually replay winner edits.
- Read-only planning or analysis tasks do not need worktrees.
- Keep task-specific scenario briefs, validation contracts, curated reference artifacts, benchmark code, and analysis outside `evox/`.
- Keep default operational run and campaign archives under `.evox-archives/`, not under tracked experiment directories.

## EvoX Control Surface

All EvoX protocol files live under `evox/`.

- main flow: `evox/AGENTS.md`
- data contract: `evox/PROTOCOL.md`
- campaign state: `evox/campaign.toml`
- campaign history: `evox/campaign-events.jsonl`
- current state: `evox/state.toml`
- append-only history: `evox/events.jsonl`

Task-specific assets live under `experiments/`.

When a user asks to execute an experiment path in the interactive session, read and follow `evox/INTERACTIVE.md` first, then `evox/AGENTS.md`.

## File Roles

- root `AGENTS.md`: governance only
- `evox/INTERACTIVE.md`: default interactive execution handoff only
- `evox/AGENTS.md`: EvoX algorithm only, including run and campaign loops
- `evox/PROTOCOL.md`: EvoX state/event schema only
- `evox/campaign.toml`: live campaign or idle seed only
- `evox/campaign-events.jsonl`: live campaign history buffer or empty idle buffer only
- `evox/state.toml`: live run state or idle seed only
- `evox/events.jsonl`: live run history buffer or empty idle buffer only
- `experiments/<task>/`: scenario, validation contract, benchmark, curated reference artifacts, and analysis for one task
- `.evox-archives/`: ignored local operational archives for ordinary finished or manually retired runs/campaigns

Do not duplicate the algorithm back into the root `AGENTS.md`.
