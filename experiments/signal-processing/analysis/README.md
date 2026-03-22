# Analysis

This analysis is owned by the signal-processing experiment. It is not part of the generic EvoX control loop.

## Entry Points

- `trajectory.py`: load archived runs and generate summary JSON plus PNG figures
- `signal_processing_demo.ipynb`: notebook walkthrough for the signal-processing demo

## Example

```bash
python3 experiments/signal-processing/analysis/trajectory.py \
  .evox-archives/signal-processing/runs/<run-id> \
  --baseline-run-dir .evox-archives/signal-processing/runs/<baseline-run-id>
```
