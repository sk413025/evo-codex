# Signal Processing Experiment

This directory holds an experiment-owned reproduction of the EvoX signal-processing case study.

## Start Here

- for a normal optimization run, read `SCENARIO.md`
- for campaign rollover validation, read `SMOKE_TEST.md`

The default usage is still to ask the current interactive Codex session to execute this experiment directly, for example:

```text
幫我執行 experiments/signal-processing
```

## File Map

- `SCENARIO.md`: normal optimization brief for this experiment
- `SMOKE_TEST.md`: controller-validation contract for campaign rollover
- `target.py`: editable candidate
- `benchmark.py`: deterministic evaluator
- `runs/`: curated reference runs only, including the promoted smoke references `run-smoke-01` and `run-smoke-02`
- `campaigns/`: curated reference campaigns only, including the promoted smoke reference `campaign-signal-processing-smoke-01`
- `analysis/`: signal-processing-specific analysis

## Notes

- `SCENARIO.md` and `SMOKE_TEST.md` stay separate on purpose:
  - `SCENARIO.md` defines the normal optimization task
  - `SMOKE_TEST.md` defines smoke-test assumptions and pass/fail criteria
- live control files remain under `evox/`
- ordinary operational archives belong under `.evox-archives/signal-processing/`
- only intentionally curated reference artifacts belong under `runs/` and `campaigns/`
- `run-smoke-01`, `run-smoke-02`, and `campaign-signal-processing-smoke-01` are the canonical curated proof that the current lifecycle closes from idle to archive and back to idle
- git graph alone is not the authoritative proof of campaign lineage; use archived run and campaign events to confirm reseeding
