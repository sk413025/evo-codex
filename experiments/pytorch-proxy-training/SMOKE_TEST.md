# PyTorch Proxy Training Smoke Test

This document defines the minimal validation contract for run-level hypothesis fan-out on the PyTorch proxy training experiment.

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

`severe stagnation -> hypothesis_fanout -> candidate comparison -> winner_selected -> run archive`

This is a controller validation target, not a score-optimization target.

## Fixed Smoke Assumptions

- run the smoke validation in a disposable repo-level git worktree
- do not reuse the main workspace's live `evox/state.toml` or `evox/events.jsonl`
- start from the current canonical benchmark of `target.py`
- use these fixed identifiers:
  - `campaign_id = "campaign-pytorch-proxy-training-smoke-01"`
  - `run_id = "run-smoke-01"`
- use these fixed campaign settings:
  - `campaign_run_budget = 1`
  - `plateau_window_runs = 1`
  - `plateau_gain_threshold = 0.010`
  - `success_threshold = 0.950`
- use these fixed run settings:
  - `search_budget = 6`
  - `window_size = 3`
  - `stagnation_threshold = 0.010`
- the smoke run should stop because the one-run smoke campaign budget is exhausted, not because the success threshold is met

## Required Event Evidence

The run-level history must contain:

1. at least three `attempt` events before fan-out
2. one `hypothesis_fanout` event triggered by severe stagnation
3. at least two returned fan-out candidates
4. one `winner_selected` event after candidate comparison
5. a final archived `state.toml` with `mode = "done"`

The campaign-level history must contain:

1. `run_started`
2. `run_completed`
3. `campaign_stopped`

## Required Artifacts

The smoke validation is successful only if all of these exist:

- `.evox-archives/pytorch-proxy-training/runs/run-smoke-01/state.toml`
- `.evox-archives/pytorch-proxy-training/runs/run-smoke-01/events.jsonl`
- `.evox-archives/pytorch-proxy-training/campaigns/campaign-pytorch-proxy-training-smoke-01/campaign.toml`
- `.evox-archives/pytorch-proxy-training/campaigns/campaign-pytorch-proxy-training-smoke-01/campaign-events.jsonl`

The final live files must show:

- `evox/campaign.toml status = "idle"`
- `evox/state.toml mode = "idle"`
- `evox/campaign-events.jsonl` is empty
- `evox/events.jsonl` is empty

## Pass / Fail

Pass when all of the following are true:

- the required event evidence above is present
- the run archive exists
- the campaign archive exists
- the final live workspace resets to the idle seed after the archived campaign stops
- the smoke validation exercised hypothesis fan-out and winner selection, not only ordinary attempts

Fail if any of the following happen:

- three stagnant attempts occur but no `hypothesis_fanout` event is recorded
- multiple fan-out candidates return but no `winner_selected` event is recorded
- the run reaches `done` but the archive is missing
- the campaign stops for the wrong reason
- the smoke validation mutates or depends on the main workspace's live `evox/` state

## Example Request

One acceptable interactive request is:

```text
幫我在隔離的 repo worktree 中執行 experiments/pytorch-proxy-training 的 hypothesis fan-out smoke test。
```

The exact operational steps are intentionally not frozen here. Codex should derive them from the existing algorithm, protocol, and experiment contracts.
