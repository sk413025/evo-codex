---
name: "evaluate-candidates"
description: "Use when EvoX needs to compare returned candidates and select one winner."
---

# Evaluate Candidates

Use this skill only when `evox/state.toml` says `mode = "comparison_required"`.

This skill is only needed when the latest `hypothesis_fanout` produced more than one returned candidate.

Follow field names and event shapes from `evox/PROTOCOL.md`.

## Steps

1. Read the latest `hypothesis_fanout` event and the returned candidate results.
2. Select one winner.
3. Cherry-pick the winner commit into the canonical workspace.
4. Rerun the benchmark in the canonical workspace after integration.
5. Update `best_primary_metric` in `evox/state.toml`.
6. Update `best_candidate_id` in `evox/state.toml`.
7. Update `canonical_head_commit` in `evox/state.toml` to the new integration commit.
8. Set `mode = "normal"`.
9. Set `last_signature` to:
   - `run-01.window-02.comparison-01|compare->winner|attempt-14`
10. Append one `winner_selected` event to `evox/events.jsonl`, including the winner branch name, winner commit, integration commit, full candidate pool, and selection basis.

## Output

- winner
- basis
- winner signature
