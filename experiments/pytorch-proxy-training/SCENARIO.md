# PyTorch Proxy Training Scenario

This file is the normal optimization brief for the PyTorch proxy training experiment.

For controller validation instead of normal optimization, use `SMOKE_TEST.md`.

## Objective

Improve a noisy deep-learning training recipe on a synthetic three-class classification task while balancing:

- validation quality
- cross-seed stability
- generalization gap
- training reliability

## Candidate Interface

Candidates must expose:

```python
def training_config() -> dict[str, object]:
    ...

def build_model(input_dim: int, num_classes: int, config: dict[str, object]) -> torch.nn.Module:
    ...
```

Candidates may also expose:

```python
def augment_batch(
    features: torch.Tensor,
    generator: torch.Generator,
    config: dict[str, object],
) -> torch.Tensor:
    ...
```

The editable surface is intentionally `code + config`:

- model architecture
- optimizer and scheduler choices
- regularization and augmentation logic
- training recipe and proxy-budget choices

## Benchmark Contract

- experiment root: `experiments/pytorch-proxy-training`
- editable candidate: `target.py`
- benchmark entrypoint: `benchmark.py`
- benchmark command template: `python3 experiments/pytorch-proxy-training/benchmark.py <candidate_path>`
- primary metric: `aggregate_score`
- metric direction: `maximize`
- benchmark output fields:
  - `aggregate_score`
  - `objective_metrics.mean_val_macro_f1`
  - `objective_metrics.val_macro_f1_std`
  - `objective_metrics.mean_generalization_gap`
  - `objective_metrics.reliability`
  - `objective_metrics.stability_score`
  - `objective_metrics.generalization_score`
  - `runtime_ms`
  - `repeat_breakdown`

When recording an `attempt` event:

- set `primary_metric_name = "aggregate_score"`
- set `primary_metric_value` from `aggregate_score`
- place task-specific metrics inside the generic `metrics` object

The benchmark runs several short training repeats and aggregates them into one score.
Training failures should be reported as benchmark results with diagnostic fields, not as silent benchmark crashes.

## Search Defaults

- target success threshold: `0.900`
- recommended search budget: `18`
- recommended window size: `3`
- recommended stagnation threshold: `0.010`

This experiment is intended to trigger summary-and-hypothesis behavior when several different training recipes stall on similar failure modes.

## Existing References

- none yet; use the baseline candidate and benchmark output as the starting reference
