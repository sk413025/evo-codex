# PyTorch Proxy Training Experiment

This directory holds a PyTorch-based EvoX experiment that exercises hypothesis-driven training changes under a medium-noise benchmark.

## Start Here

- for a normal optimization run, read `SCENARIO.md`
- for controller validation, read `SMOKE_TEST.md`

The default usage is still to ask the current interactive Codex session to execute this experiment directly, for example:

```text
幫我執行 experiments/pytorch-proxy-training
```

## File Map

- `SCENARIO.md`: normal optimization brief for this experiment
- `SMOKE_TEST.md`: controller-validation contract for hypothesis fan-out
- `target.py`: editable training candidate
- `benchmark.py`: aggregate multi-seed PyTorch evaluator
- `runs/`: curated reference runs only
- `campaigns/`: curated reference campaigns only

## Notes

- this is a proxy training loop, not a full long-running research workload
- the benchmark aggregates multiple repeats into one `aggregate_score`
- candidate identity lives in git commits, not in checkpoints or logs
- heavy training artifacts belong in experiment-owned archives or `.evox-archives/`
