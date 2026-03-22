---
name: "campaign-transition"
description: "Use when a formal EvoX run reaches done and the campaign must either reseed the next run or finalize and reset the live workspace to idle."
---

# Campaign Transition

Use this skill only when `evox/state.toml` says `mode = "done"` and `evox/campaign.toml` says `status = "active"`.

This skill implements the campaign-transition branch defined in `evox/AGENTS.md`. It is a helper, not a separate algorithm authority.

Follow field names and event shapes from `evox/PROTOCOL.md`.

## Steps

1. Read the finished run archive and the live `evox/state.toml`.
2. Append one `run_completed` event to `evox/campaign-events.jsonl`.
3. Update `evox/campaign.toml`:
   - refresh `latest_completed_run_id`
   - refresh `latest_completed_run_gain`
   - update `campaign_best_*` if needed
   - update `strategy_memory`
   - update `hypothesis_memory`
   - update `consecutive_plateau_runs`
4. If the campaign now meets a stop rule:
   - append `campaign_completed` or `campaign_stopped`
   - archive the finished campaign under `campaign_archive_dir`
   - reset the live `evox/` files to the idle seed
   - stop without creating a new run
5. Otherwise:
   - choose the next `run_id`
   - choose a new initial `strategy_id` and `strategy_label`
   - rewrite `evox/state.toml` for the next run
   - clear the live `evox/events.jsonl`
   - append one `run_reseeded` event
   - append one `run_started` event
   - update `active_run_id` and `next_run_id` in `evox/campaign.toml`

## Output

- campaign decision: completed, stopped, or reseeded
- next run id if reseeded
- next strategy label if reseeded
- reason summary
