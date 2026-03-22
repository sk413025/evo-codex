# Signal Processing Scenario

This file is the normal optimization brief for the signal-processing experiment.

For controller validation instead of normal optimization, use `SMOKE_TEST.md`.

## Objective

Improve signal filtering on a noisy, changing time series while balancing:

- fidelity
- smoothness
- lag
- false trend changes

## Candidate Interface

Candidates must expose:

```python
def filter_signal(signal: np.ndarray) -> np.ndarray:
    ...
```

## Benchmark Contract

- experiment root: `experiments/signal-processing`
- editable candidate: `target.py`
- benchmark entrypoint: `benchmark.py`
- benchmark command template: `python3 experiments/signal-processing/benchmark.py <candidate_path>`
- primary metric: `combined_score`
- metric direction: `maximize`
- benchmark output fields:
  - `combined_score`
  - `objective_metrics.fidelity`
  - `objective_metrics.smoothness`
  - `objective_metrics.lag`
  - `objective_metrics.false_trend_changes`
  - `runtime_ms`

When recording an `attempt` event:

- set `primary_metric_name = "combined_score"`
- set `primary_metric_value` from `combined_score`
- place task-specific metrics inside the generic `metrics` object

## Search Defaults

- target success threshold: `0.995`
- recommended search budget: `100`
- recommended window size: `10`
- recommended stagnation threshold: `0.015`

For controller pressure testing, the success threshold is intentionally set above the current one-shot result so the run has room to exercise multi-attempt search, window review, and hypothesis-driven fan-out.

## Existing References

- `analysis/trajectory.py`: task-specific plotting entrypoint
- curated reference runs may appear under `runs/` when intentionally promoted into git

Use any curated references as context, not as a hard-coded template to copy mechanically.
