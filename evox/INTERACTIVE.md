# EvoX Interactive Handoff

This file defines the default interactive execution path.

## Trigger

Use this flow when the user asks the current interactive Codex session to execute an experiment path such as `experiments/signal-processing`.

If the goal is controller validation rather than a normal live campaign, start from an isolated repo-level git worktree and use the experiment-owned `SMOKE_TEST.md` as the validation contract if that experiment provides one.

## Inputs

Interactive Codex should gather these inputs directly:

- the experiment root, for example `experiments/signal-processing`
- the experiment-local `AGENTS.md`
- the experiment-local `SCENARIO.md`
- the experiment-local `README.md`
- the experiment benchmark and editable target files
- any experiment-owned benchmark summaries or analysis docs needed to choose an initial strategy
- the generic EvoX algorithm and protocol docs under `evox/`

## Execution Brief

Interactive Codex should synthesize one in-memory execution brief before the live campaign starts.

Do not write this prompt or brief to disk.

The brief must include:

- `task_id`
- `task_root`
- `run_id`
- `archive_dir`
- `worktree_root`
- `candidate_branch_prefix`
- `integration_mode`
- `goal`
- `editable_scope`
- `benchmark_command`
- `primary_metric_name`
- `metric_direction`
- `success_threshold`
- `search_budget`
- `window_size`
- `stagnation_threshold`
- `strategy_id`
- `strategy_label`
- `active_strategy_note`
- `next_action`

Unless the user explicitly asks to promote a run into curated experiment artifacts, choose:

- `archive_dir = ".evox-archives/<task>/runs/<run_id>"`
- `campaign_archive_dir = ".evox-archives/<task>/campaigns/<campaign_id>"`

## Interactive Behavior

After the execution brief is synthesized, interactive Codex should:

1. If `evox/campaign.toml status = "idle"`, initialize a fresh campaign from the experiment docs. Otherwise, resume the live campaign already described by `evox/campaign.toml`.
2. If `evox/state.toml mode = "idle"`, initialize the active run. Otherwise, resume the live run already described by `evox/state.toml`.
3. Start the live run immediately.
4. Use `evox/AGENTS.md` for both the run-scoped candidate loop and the campaign-level continuation logic.
5. When the run reaches `mode = "done"`, stay inside `evox/AGENTS.md` and follow its campaign loop to decide whether to reseed the next run or finalize the campaign.
6. If the campaign finalizes, leave the live `evox/` files in the idle seed rather than preserving the terminal snapshot as the committed baseline.
7. Use git worktrees for mutating candidates.

Severe stagnation requires explicit hypothesis enumeration before the run can branch.
When multiple hypotheses are credible, fan out to as many accepted hypotheses as needed, with a hard cap of three.

If the user explicitly asks for planning only, stop after the campaign and run briefs are prepared conceptually and do not initialize `evox/campaign.toml` or `evox/state.toml`.
