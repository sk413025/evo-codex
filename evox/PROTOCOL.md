# EvoX Protocol

This file defines the EvoX data contract only.

## Run State File

`state.toml` is the current snapshot.

Required shape:

```toml
run_id = ""
task_id = ""
archive_dir = ""
worktree_root = ""
candidate_branch_prefix = ""
canonical_head_commit = ""
integration_mode = "cherry-pick"
window_index = 0
window_start_iteration = 0
next_attempt_index = 0
strategy_id = ""
strategy_label = ""
mode = "idle"
last_signature = ""
goal = ""
editable_scope = ""
benchmark_command = ""
primary_metric_name = ""
metric_direction = ""
success_threshold = 0.0
search_budget = 0
window_size = 0
stagnation_threshold = 0.0
baseline_primary_metric = 0.0
best_primary_metric = 0.0
best_candidate_id = ""
active_strategy_note = "idle seed"
next_action = ""
```

When `mode = "idle"`, `state.toml` is the reusable live seed with no active run. In idle mode, the identity fields may be empty, the numeric counters may be `0`, and `events.jsonl` may be empty.

## Campaign State File

`campaign.toml` is the current task-level snapshot above individual runs.

Required shape:

```toml
campaign_id = ""
task_id = ""
task_root = ""
campaign_archive_dir = ""
status = "idle"
active_run_id = ""
next_run_id = ""
success_threshold = 0.0
metric_direction = ""
campaign_run_budget = 0
plateau_window_runs = 0
plateau_gain_threshold = 0.0
campaign_best_primary_metric = 0.0
campaign_best_run_id = ""
campaign_best_candidate_id = ""
campaign_best_commit = ""
campaign_best_archive_dir = ""
latest_completed_run_id = ""
latest_completed_run_gain = 0.0
consecutive_plateau_runs = 0
next_run_seed_source = ""
```

When `status = "idle"`, `campaign.toml` is the reusable live seed with no active campaign. In idle mode, the identity fields may be empty, the numeric counters may be `0`, `campaign-events.jsonl` may be empty, and `strategy_memory` / `hypothesis_memory` may be omitted entirely until a campaign is initialized.

## Run Event File

`events.jsonl` is append-only. One JSON object per line.

An empty `events.jsonl` is valid when `state.toml mode = "idle"`.

Allowed `event_type` values only:

- `attempt`
- `strategy_shift`
- `hypothesis_fanout`
- `winner_selected`

Legacy archived runs may still contain `parallel_exploration`. Treat it as the legacy predecessor of `hypothesis_fanout`.

## Event Shapes

Attempt event:

```json
{"event_type":"attempt","run_id":"run-01","task_id":"task-01","window_index":1,"attempt_index":3,"strategy_id":"strategy-01","strategy_label":"explore_broadly","operator":"local_refiner","candidate_id":"attempt-003","parent_candidate_id":"attempt-002","seed_run_id":"run-01","seed_commit":"abc0000","worktree_path":".evox-worktrees/task-01/run-01/attempt-003","branch_name":"evox/task-01/run-01/attempt-003","candidate_commit":"abc1234","primary_metric_name":"score","primary_metric_value":0.642,"best_primary_metric_after":0.642,"delta_from_best_before":0.007,"delta_from_baseline":0.031,"metrics":{"score":0.642,"constraint_violation":0.03,"runtime_ms":182.4},"accepted_as_best":true,"next_action":"retry-local"}
```

`seed_commit` should record the canonical commit that seeded the current attempt branch.
`seed_run_id` should identify the run that supplied that seed context, even when the seed commit is unchanged from the prior run.
`parent_candidate_id` is the logical predecessor in the search lineage. The formal candidate commit message should use the same value in `parent=<candidate>`, even when the git branch still starts from the unchanged canonical `seed_commit`.

Strategy shift event:

```json
{"event_type":"strategy_shift","run_id":"run-01","task_id":"task-01","window_index":2,"from_strategy_id":"strategy-01","to_strategy_id":"strategy-02","from_strategy_label":"explore_broadly","to_strategy_label":"exploit_local_basin","trigger":"stagnation","window_start_iteration":11,"window_end_iteration":20,"window_improvement":0.011,"reason_summary":"broad exploration is no longer producing meaningful gains","signature":"run-01.window-02|stagnation->shift|strategy-01->strategy-02"}
```

Hypothesis fan-out event:

```json
{"event_type":"hypothesis_fanout","run_id":"run-01","task_id":"task-01","window_index":6,"strategy_id":"strategy-04","strategy_label":"hypothesis_probe","trigger":"severe_stagnation","fanout_requested":4,"fanout_actual":3,"selected_hypotheses":[{"hypothesis_id":"hypothesis-01","summary":"local coefficient tuning can still unlock score","target_mechanism":"parameter sensitivity","suggested_operator":"local_refiner","reason_selected":"best low-risk follow-up to recent near-miss"},{"hypothesis_id":"hypothesis-02","summary":"structural denoiser change may fix trend reversals","target_mechanism":"algorithm family shift","suggested_operator":"structural_explorer","reason_selected":"largest remaining error source points to architecture mismatch"},{"hypothesis_id":"hypothesis-03","summary":"reframe objective handling around robustness first","target_mechanism":"search framing","suggested_operator":"freeform_explorer","reason_selected":"current search framing appears saturated"}],"spawned_candidates":["attempt-061","attempt-062","attempt-063"],"signature":"run-01.window-06|severe_stagnation->fanout|actual=3"}
```

Winner event:

```json
{"event_type":"winner_selected","run_id":"run-01","task_id":"task-01","window_index":6,"comparison_id":"comparison-01","winner_candidate":"attempt-063","winner_branch_name":"evox/task-01/run-01/attempt-063","winner_commit":"def5678","integration_commit":"fedcba9","candidate_pool":["attempt-061","attempt-062","attempt-063"],"selection_basis":"score_and_risk","signature":"run-01.window-06.comparison-01|compare->winner|attempt-063"}
```

## Campaign Event File

`campaign-events.jsonl` is append-only. One JSON object per line.

An empty `campaign-events.jsonl` is valid when `campaign.toml status = "idle"`.

Allowed `event_type` values only:

- `run_started`
- `run_completed`
- `run_reseeded`
- `campaign_completed`
- `campaign_stopped`

Run started event:

```json
{"event_type":"run_started","campaign_id":"campaign-01","task_id":"task-01","run_id":"run-03","run_archive_dir":".evox-archives/task-01/runs/run-03","seed_source":"previous_run_winner","seed_run_id":"run-02","seed_candidate_id":"attempt-024","seed_commit":"abc1234","baseline_primary_metric":0.912,"strategy_id":"strategy-03","strategy_label":"constraint_reframe"}
```

Run completed event:

```json
{"event_type":"run_completed","campaign_id":"campaign-01","task_id":"task-01","run_id":"run-03","archive_dir":".evox-archives/task-01/runs/run-03","run_start_baseline":0.912,"run_best_primary_metric":0.926,"run_gain":0.014,"winning_candidate_id":"attempt-024","winning_commit":"abc1234","final_strategy_label":"constraint_reframe","strategies_observed":["constraint_reframe","residual_probe"],"strategy_outcomes":[{"strategy_label":"constraint_reframe","windows_observed":1,"gain":0.009,"outcome":"mixed"},{"strategy_label":"residual_probe","windows_observed":1,"gain":0.005,"outcome":"breakthrough"}],"hypothesis_outcomes":[{"hypothesis_summary_key":"residual_gate","target_mechanism":"constraint tuning","best_gain":0.005,"outcome":"mixed"}],"stop_reason":"budget_exhausted"}
```

Run reseeded event:

```json
{"event_type":"run_reseeded","campaign_id":"campaign-01","task_id":"task-01","from_run_id":"run-03","to_run_id":"run-04","seed_source":"previous_run_winner","seed_run_id":"run-03","seed_candidate_id":"attempt-024","seed_commit":"abc1234","baseline_primary_metric":0.926,"chosen_strategy_id":"strategy-04","chosen_strategy_label":"turn_budgeted_refinement","reason_summary":"residual probes improved turn stability but stalled on fidelity, so the next run starts from the integrated winner with a tighter local strategy"}
```

Campaign continuation is defined by these reseed/start events plus archived state.
The git DAG may still look flat when `seed_commit` stays equal to the unchanged canonical baseline.
When that happens, the commit subject may still name a non-baseline `parent=<candidate>` because `parent=` tracks logical search lineage, not literal git ancestry.

Campaign completed event:

```json
{"event_type":"campaign_completed","campaign_id":"campaign-01","task_id":"task-01","final_run_id":"run-04","final_primary_metric":0.951,"reason_summary":"campaign best met the success threshold"}
```

Campaign stopped event:

```json
{"event_type":"campaign_stopped","campaign_id":"campaign-01","task_id":"task-01","final_run_id":"run-05","final_primary_metric":0.944,"reason_summary":"three consecutive plateau runs produced no meaningful gain"}
```

## Identifier Rules

Use readable identifiers and indices:

- `campaign_id = "campaign-01"`
- `run_id = "run-01"`
- `task_id = "task-01"`
- `campaign_archive_dir = ".evox-archives/task-01/campaigns/campaign-01"`
- `archive_dir = ".evox-archives/task-01/runs/run-01"`
- `worktree_root = ".evox-worktrees/task-01/run-01"`
- `candidate_branch_prefix = "evox/task-01/run-01"`
- `window_index = 1`
- `attempt_index = 3`
- `strategy_id = "strategy-02"`
- `hypothesis_id = "hypothesis-02"`
- `comparison_id = "comparison-01"`
- `candidate_id = "attempt-003"`

Increment rules:

- increment `attempt_index` after every benchmarked attempt
- increment `window_index` when a new search window starts
- increment `run_id` only when the campaign reseeds a fresh run
- replace `strategy_id` only when the active strategy changes
- create a new `comparison_id` only when comparing multiple candidates
- create a new `hypothesis_id` for each explicitly recorded candidate hypothesis
- keep `strategy_label` human-readable so analysis can group attempts without a lookup table
- derive `branch_name` as `<candidate_branch_prefix>/<candidate_id>`
- derive `worktree_path` as `<worktree_root>/<candidate_id>`
- keep exactly one formal `candidate_commit` per benchmarked attempt
- carry `seed_commit` into every `attempt` event
- carry `seed_run_id`, `seed_candidate_id`, and `seed_commit` into every `run_started` and `run_reseeded` event
- keep the live campaign files under `evox/`; archive ordinary runs under `.evox-archives/`
- promote into tracked `experiments/<task>/runs/` or `experiments/<task>/campaigns/` only when intentionally curating a reference artifact
- after a terminal campaign is archived, reset the live `evox/` files to the idle seed

## Demo Run Archival

Formal runs should be archived under:

- `<archive_dir>/state.toml`
- `<archive_dir>/events.jsonl`

Any benchmark summaries, figures, or notebooks are experiment-owned extras outside the core protocol.

Formal campaigns should be archived under:

- `<campaign_archive_dir>/campaign.toml`
- `<campaign_archive_dir>/campaign-events.jsonl`

## Worktree Retention

- keep candidate branches and candidate commits after the run for auditability
- remove candidate worktrees after the run ends
- only the canonical workspace may receive the final winner integration commit

## Signature Rule

Use human-readable signatures:

- `run-01.window-01|stagnation->shift|strategy-01->strategy-02`
- `run-01.window-02|severe_stagnation->fanout|actual=3`
- `run-01.window-02.comparison-01|compare->winner|attempt-14`
