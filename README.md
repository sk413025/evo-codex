# EvoX

EvoX is a git-native experimentation repo where Codex runs iterative optimization loops over benchmarkable candidate changes. This repo follows the EvoX framework introduced in Liu et al., *EvoX: Meta-Evolution for Automated Discovery* (arXiv:2602.23413). Search control, state transitions, and campaign history live in instructions plus structured state files, while speculative candidate edits happen in isolated git worktrees.

## Quick Start

To run an experiment from the current interactive Codex session, ask it to execute an experiment path directly, for example:

```text
Run experiments/signal-processing
```

- for a normal optimization run, start with the experiment's `SCENARIO.md`
- for controller validation or smoke testing, start with the experiment's `SMOKE_TEST.md`
- the default interactive handoff lives in `evox/INTERACTIVE.md`

## Choose an Experiment

- `experiments/signal-processing`: deterministic signal-processing optimization example with curated smoke lifecycle references
- `experiments/pytorch-proxy-training`: PyTorch proxy training example that exercises hypothesis fan-out under a medium-noise benchmark

## How the Docs Are Split

- `README.md`: human operator landing page
- root `AGENTS.md`: repository governance only
- `evox/INTERACTIVE.md`: default interactive execution path
- `evox/AGENTS.md`: EvoX run loop and campaign loop
- `evox/PROTOCOL.md`: EvoX state and event schema
- `experiments/<task>/`: task-specific scenario, benchmark, validation contract, and analysis

## Operational Notes

- live control files stay under `evox/`
- speculative mutating candidates run in isolated git worktrees under `.evox-worktrees/`
- ordinary local run and campaign archives belong under `.evox-archives/`
- this repo intentionally does not use runtime code to control the optimization loop

## Reference

Liu, Shu, et al. *EvoX: Meta-Evolution for Automated Discovery*. arXiv:2602.23413, 2026. DOI: `10.48550/arXiv.2602.23413`. Paper: <https://arxiv.org/abs/2602.23413>

```bibtex
@article{liu2026evox,
  title={EvoX: Meta-Evolution for Automated Discovery},
  author={Liu, Shu and Agarwal, Shubham and Maheswaran, Monishwaran and Cemri, Mert and Li, Zhifei and Mang, Qiuyang and Naren, Ashwin and Boneh, Ethan and Cheng, Audrey and Pan, Melissa Z. and Du, Alexander and Keutzer, Kurt and Cheung, Alvin and Dimakis, Alexandros G. and Sen, Koushik and Zaharia, Matei and Stoica, Ion},
  journal={arXiv preprint arXiv:2602.23413},
  year={2026},
  doi={10.48550/arXiv.2602.23413},
  url={https://arxiv.org/abs/2602.23413}
}
```
