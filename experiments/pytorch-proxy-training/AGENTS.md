# PyTorch Proxy Training Experiment

This `AGENTS.md` applies to the `pytorch-proxy-training` experiment subtree.

## Entry Rules

- For a normal execution request in the current interactive session, use `SCENARIO.md`.
- For controller validation, use `SMOKE_TEST.md`.

## Execution Rules

- Read `../../evox/AGENTS.md`, `../../evox/INTERACTIVE.md`, and `../../evox/PROTOCOL.md` before live execution.
- Treat execution as a live campaign that may contain multiple runs until campaign stop or completion.
- Mutating candidates for this experiment must run in dedicated git worktrees, not in the canonical workspace.
- For smoke validation, run in an isolated repo-level git worktree and do not reuse the main workspace's live `../../evox/state.toml` or `../../evox/events.jsonl`.
- For planning-only work, do not edit `../../evox/state.toml` or `../../evox/events.jsonl`, and do not create `.evox-worktrees/`.

## Local Facts

- Editable target: `target.py`
- Benchmark entrypoint: `benchmark.py`
- Primary metric: `aggregate_score`
