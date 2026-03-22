---
name: "meta-optimizer"
description: "Use when EvoX reaches ordinary stagnation and needs a new strategy shift."
---

# Meta Optimizer

Use this skill only when `evox/state.toml` says `mode = "shift_required"`.

This skill is run-scoped only. Do not use it to create the next run. Campaign continuation belongs to `$campaign-reseed`.

Follow field names and event shapes from `evox/PROTOCOL.md`.

## Steps

1. Read the latest window in `evox/events.jsonl`.
2. Choose the next `strategy_id`.
3. Choose a human-readable `strategy_label`.
4. Rewrite `active_strategy_note` and `next_action` in `evox/state.toml`.
5. Preserve the current git execution fields in `evox/state.toml`:
   - `worktree_root`
   - `candidate_branch_prefix`
   - `canonical_head_commit`
   - `integration_mode`
6. Set `mode = "normal"`.
7. Set `last_signature` to:
   - `run-01.window-01|stagnation->shift|strategy-01->strategy-02`
8. Append one `strategy_shift` event to `evox/events.jsonl`, including readable strategy labels and window improvement context.

## Output

- failure mode
- new strategy id
- new strategy label
- shift signature
