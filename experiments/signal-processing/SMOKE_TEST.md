# Signal Processing Smoke Test

This document defines the minimal validation contract for campaign rollover on the signal-processing experiment.

It exists to constrain the smoke test, not to replace Codex's execution reasoning.

## Source of Truth

Use these files together:

- `../../evox/AGENTS.md`: EvoX run loop and campaign loop
- `../../evox/INTERACTIVE.md`: interactive execution handoff
- `../../evox/PROTOCOL.md`: live state and event contracts
- `SCENARIO.md`: normal experiment brief

This file adds only the smoke-test-specific assumptions and success conditions.

## Goal

Validate this closed loop in isolation:

`run reaches done -> run archive -> campaign memory update -> next run seed -> run+1 starts`

This is a controller validation target, not a score-optimization target.

## Fixed Smoke Assumptions

- run the smoke validation in a disposable repo-level git worktree
- do not reuse the main workspace's live `evox/state.toml` or `evox/events.jsonl`
- start from the current canonical benchmark of `target.py`
- use these fixed identifiers:
  - `campaign_id = "campaign-signal-processing-smoke-01"`
  - `run_id = "run-smoke-01"`
  - `next_run_id = "run-smoke-02"`
- use these fixed campaign settings:
  - `campaign_run_budget = 2`
  - `plateau_window_runs = 2`
  - `plateau_gain_threshold = 0.0001`
  - `success_threshold = 1.001`
- use these fixed run settings:
  - `search_budget = 3`
  - `window_size = 3`
  - `stagnation_threshold = 0.0001`
- seed `baseline_primary_metric` and `best_primary_metric` from the current canonical benchmark result
- the smoke campaign should stop because the campaign run budget is exhausted, not because the success threshold is met

## Expected Event Sequence

The campaign-level history must contain this exact sequence:

1. `run_started`
2. `run_completed`
3. `run_reseeded`
4. `run_started`
5. `run_completed`
6. `campaign_stopped`

The second run must begin only after the first run reaches `mode = "done"` and is archived.
The second run is expected to continue from the first run at the campaign level even if both runs branch from the same unchanged canonical baseline commit.

## Required Artifacts

The smoke validation is successful only if all of these exist:

- `.evox-archives/signal-processing/runs/run-smoke-01/state.toml`
- `.evox-archives/signal-processing/runs/run-smoke-01/events.jsonl`
- `.evox-archives/signal-processing/runs/run-smoke-02/state.toml`
- `.evox-archives/signal-processing/runs/run-smoke-02/events.jsonl`
- `.evox-archives/signal-processing/campaigns/campaign-signal-processing-smoke-01/campaign.toml`
- `.evox-archives/signal-processing/campaigns/campaign-signal-processing-smoke-01/campaign-events.jsonl`

The final live files must show:

- `evox/campaign.toml status = "idle"`
- `evox/state.toml mode = "idle"`
- `evox/campaign-events.jsonl` is empty
- `evox/events.jsonl` is empty

## Pass / Fail

Pass when all of the following are true:

- the exact event sequence above is present
- run archives exist for both smoke runs
- a raw campaign archive exists for the smoke campaign
- the final live workspace resets to the idle seed after the archived campaign stops
- the campaign stops because the two-run smoke budget is exhausted

A successful smoke run may later be promoted into tracked `runs/` or `campaigns/`, but that promotion is optional and separate from passing the validation itself.

This repo currently keeps one promoted smoke reference under:

- `runs/run-smoke-01/`
- `runs/run-smoke-02/`
- `campaigns/campaign-signal-processing-smoke-01/`

Fail if any of the following happen:

- `run-smoke-01` ends but no `run_reseeded` event is recorded
- `run-smoke-02` never starts
- the first run reaches `done` but the archive is missing
- the campaign stops for the wrong reason
- the smoke validation mutates or depends on the main workspace's live `evox/` state

## Example Request

One acceptable interactive request is:

```text
幫我在隔離的 repo worktree 中執行 experiments/signal-processing 的 campaign rollover smoke test。
```

The exact operational steps are intentionally not frozen here. Codex should derive them from the existing algorithm, protocol, and experiment contracts.
