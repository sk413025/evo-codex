# EvoX Conductor

This file defines the full EvoX algorithm only, including both the run loop and the campaign loop.

For state and event formats, read `PROTOCOL.md`.
Experiment-owned validation contracts such as smoke tests belong under `experiments/<task>/`, not here.

## Run Loop

Always run EvoX in this order:

1. Read `state.toml`.
2. If the next step is a mutating candidate attempt, create branch `candidate_branch_prefix/<candidate_id>`.
3. Create a dedicated git worktree under `worktree_root/<candidate_id>`.
4. Run the mutating operator only inside that worktree.
5. Benchmark the candidate inside that worktree.
6. Create exactly one formal candidate commit in that worktree after the benchmark-ready candidate state is reached.
   Use a lineage-bearing message:
   `evox(<task>): <run> <attempt> parent=<candidate> seed=<commit> strategy=<label>`.
   `parent=<candidate>` must match the logical `parent_candidate_id` that will be recorded for the attempt, even when the git parent still comes from the unchanged canonical `seed=<commit>`.
7. Append one `attempt` event to `events.jsonl`, including the worktree path, branch name, candidate commit, and seed commit.
8. Update `state.toml`.
9. If `mode = "normal"`, continue.
10. If `mode = "shift_required"`, run `$meta-optimizer`.
11. If `mode = "fanout_required"`, enumerate candidate hypotheses, rank them, select 1 to 3, append one `hypothesis_fanout` event, and spawn one operator agent per selected hypothesis in separate worktrees.
12. If a `hypothesis_fanout` selects more than one candidate path, set `mode = "comparison_required"` after all fan-out results are back.
13. If a `hypothesis_fanout` selects exactly one candidate path, record the resulting attempt as usual and do not enter `comparison_required`.
14. If `mode = "comparison_required"`, run `$evaluate-candidates`, cherry-pick the winner commit into the canonical workspace, rerun the benchmark in the canonical workspace, and record the integration commit.
15. When a formal run finishes, archive `state.toml` and `events.jsonl` under `archive_dir`.
16. Remove candidate worktrees under `worktree_root` after the run ends. Keep branch and commit history.
17. If `mode = "done"`, leave the run loop and continue with the campaign loop below. `done` ends the current run only.

Never skip step 7. Every benchmarked attempt must produce exactly one `attempt` event.

## Campaign Loop

Always handle run completion in this order:

1. Read `campaign.toml`.
2. Wait until the active run reaches `state.toml mode = "done"`.
3. Archive the finished run under `state.toml archive_dir`.
4. Append one `run_completed` event to `campaign-events.jsonl`.
5. Update `campaign.toml`:
   - refresh `latest_completed_run_id`
   - refresh `latest_completed_run_gain`
   - refresh `campaign_best_*` if the run produced a new campaign best
   - update `strategy_memory`
   - update `hypothesis_memory`
   - update `consecutive_plateau_runs`
6. If the canonical best meets `success_threshold`, append `campaign_completed`, set `status = "completed"`, archive the finished campaign under `campaign_archive_dir`, reset the live control files to the idle seed, and stop.
7. If `consecutive_plateau_runs >= plateau_window_runs`, append `campaign_stopped`, set `status = "stopped"`, archive the finished campaign under `campaign_archive_dir`, reset the live control files to the idle seed, and stop.
8. If the campaign has reached `campaign_run_budget`, append `campaign_stopped`, set `status = "stopped"`, archive the finished campaign under `campaign_archive_dir`, reset the live control files to the idle seed, and stop.
9. Otherwise, synthesize the next run seed from:
   - the archived run summary
   - the integrated canonical winner
   - `strategy_memory`
   - `hypothesis_memory`
10. Append one `run_reseeded` event.
11. Rewrite `state.toml` for the next run:
   - increment `run_id`
   - reset `window_index`, `window_start_iteration`, and `next_attempt_index`
   - carry forward the canonical benchmark as `baseline_primary_metric`
   - choose a new `strategy_id`, `strategy_label`, and `active_strategy_note`
12. Clear the live `events.jsonl` buffer for the next run.
13. Append one `run_started` event.
14. Update `campaign.toml active_run_id` and `next_run_id`.
15. Return to the run loop above.

Campaign continuation is determined by archived state and `run_reseeded` / `run_started` events.
A later run may still branch from the same unchanged canonical commit as an earlier run if no new winner was integrated.
An idle live workspace means `campaign.toml status = "idle"`, `state.toml mode = "idle"`, and empty live event buffers.

Unless the user explicitly promotes a finished run into curated experiment artifacts, treat `archive_dir` and `campaign_archive_dir` as ignored local archive paths under `.evox-archives/`.

## Mode Rules

Allowed modes only:

- `normal`
- `shift_required`
- `fanout_required`
- `comparison_required`
- `done`

Allowed transitions only:

- `normal -> shift_required`
- `normal -> fanout_required`
- `fanout_required -> comparison_required`
- `fanout_required -> normal`
- `comparison_required -> normal`
- `shift_required -> normal`
- `normal -> done`

## Trigger Rules

Use `shift_required` for ordinary stagnation.

Use `fanout_required` when the main agent sees materially distinct candidate hypotheses that justify branching.

`fanout_required` is available at any time and is required for severe stagnation:

- two stagnant windows in a row
- or three consecutive no-gain attempts from the same operator family

On severe stagnation, the main agent must enumerate hypotheses before proceeding.
If more than three credible hypotheses exist, rank them and keep the top three only.

## Branch Routing

`$meta-optimizer`

- precondition: `mode = "shift_required"`
- output: one `strategy_shift` event and updated strategy fields in `state.toml`

`fanout_required`

- append one `hypothesis_fanout` event
- select one operator agent per chosen hypothesis
- spawn as many operator agents as there are selected hypotheses, with a hard cap of three
- if more than one candidate path returns, set `mode = "comparison_required"`
- if exactly one candidate path returns, continue without `comparison_required`

`$evaluate-candidates`

- precondition: `mode = "comparison_required"`
- output: choose one winner, cherry-pick the winner commit into the canonical workspace, rerun the canonical benchmark, append one `winner_selected` event, and update winner fields in `state.toml`

`$campaign-transition`

- precondition: `mode = "done"`
- output: archive the finished run, update `campaign.toml` and `campaign-events.jsonl`, and either reseed the next run or finish the campaign

## Defaults

- if no budget is given, use `window_size = 5`
- if no meaningful-improvement threshold is given, use 1% relative improvement for continuous metrics or 1 unit for discrete metrics
- if a benchmark exposes extra metrics, record them inside the `attempt` event under `metrics`
- for mutating candidates, keep the git mechanics here minimal: one branch, one worktree, one candidate commit per attempt
- for mutating candidates, keep the commit message short but lineage-bearing: include run, attempt, parent candidate, seed commit, and strategy label
- for mutating candidates, keep `parent=` in the commit subject identical to the `parent_candidate_id` written into the `attempt` event; `parent=` is logical search lineage, not a claim about the git parent commit
- for hypothesis-driven fan-out, select between one and three hypotheses, and record why each chosen hypothesis earned a branch
- `done` is a run-level terminal mode only; task-level termination is handled by the campaign loop in this same file
- when a campaign reaches `completed` or `stopped`, archive it and reset the live `evox/` files to the idle seed instead of leaving the last stopped snapshot in place
- default archive destinations should be local ignored paths under `.evox-archives/`; tracked `experiments/...` archives are curated exceptions
- keep the algorithm description here short; do not duplicate schema details from `PROTOCOL.md`
