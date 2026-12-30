# Status line coverage

Compared the 33 canonical IDs and descriptions with the [CLI 0.180.0 picker](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/tui/src/bottom_pane/status_line_setup.rs). All 33 IDs match. Legacy aliases are outside the preference format. The context split was also checked against a running Desktop session. This comparison establishes picker coverage, not live runtime equivalence.

M denotes session_meta on replay. S denotes turn_context or event_msg.thread_settings_applied.thread_settings. U denotes event_msg.token_count.info. L denotes token_count.rate_limits with explicit limit_id codex. Other or unidentified buckets are ignored. A dash means no observation. Quotas can expire without a new event. The CLI can use live runtime state, repository data, processing tier and billing information absent from this file.

| Field ID | Local source and cadence | Fallback or qualification |
|---|---|---|
| model | S model | Recorded ID |
| model-with-reasoning | S model plus effort, omits processing tier | Missing effort shown as dash |
| reasoning | S effort or reasoning_effort | No guess from model |
| current-dir | M or S cwd | Hide full path until revealed |
| project-name | M/S cwd basename | Mark basename as approximate |
| hostname | Local gethostname at startup | Sidecar host only |
| git-branch | M git.branch on replay | Label as initial snapshot |
| pull-request-number | Future trusted local PR cache on change | Unavailable without verified cache |
| branch-changes | Future local repository adapter on change | Unavailable until semantics verified |
| run-state | task_started, task_complete or turn_aborted | Last event, no liveness claim |
| permissions | S active_permission_profile.id or sandbox_policy.type | Partial recorded policy only |
| approval-mode | S approval_policy | Unknown when absent |
| context-remaining | U complement of estimated utilization | Clear after compaction until fresh data |
| context-used | U last_token_usage.total_tokens divided by model_context_window | Approximate, clamp to 0–100%, reject invalid denominator |
| five-hour-limit | L matching 300-minute account window | 100 minus used_percent. Mark expired after resets_at |
| weekly-limit | L matching 10080-minute account window | Same expiry rule. Never invent a reset |
| codex-version | M cli_version | Recorded writer version |
| context-window-size | U model_context_window or task_started | No hardcoded model maximum |
| used-tokens | U total_token_usage.total_tokens | Cumulative session total |
| total-input-tokens | U total_token_usage.input_tokens | Do not re-add cached input |
| total-output-tokens | U total_token_usage.output_tokens | Do not re-add reasoning tokens |
| thread-credits | Unavailable without thread ledger | Never use account balance |
| estimated-thread-cost | Unavailable without thread cost record | No subscription pricing guess |
| thread-id | M id | Pinned thread identity |
| fast-mode | S service_tier if explicitly recognized | Requested tier only unless effective tier verified |
| daybreak | Explicit S daybreak if exposed | Otherwise unavailable |
| raw-output | Unavailable | Otherwise unavailable |
| thread-name | M thread_name or thread_name_updated | Never derive from a prompt |
| thread-title | Recorded thread name | Fall back to thread ID |
| workspace-headline | Unavailable | Otherwise unavailable |
| task-progress | Recognized update_plan call on append | Completed count over step count, no step text |
| profile | Explicit S profile if present | Never assume global default |
| provider | M model_provider or S model_provider_id | Model provider ID, as in picker |


## Display refinements

The task bar uses the same completed and total counts as task-progress. It stays hidden when the checklist is absent. Meter cells still round the context estimate to the nearest five percentage points. The numeric reading updates immediately. Field colors follow the field when reordered. All 33 IDs and source mappings are unchanged.

## Context breakdown

The last usage snapshot supplies input and output only when their sum equals the recorded total. Cached input is a subset of input. Missing or inconsistent details fall back to input or total, never invented zeros. Available capacity subtracts used tokens from the recorded window, floored at zero. Each grid cell represents approximately one percent.

The source chart separately counts visible text characters in recognized response items through that snapshot. It resets at compaction and excludes images, reasoning records and unrecognized structures. User-role messages may include injected context. Truncation, repeated instructions and tool transformations can change what actually enters the model. These percentages describe logged text only. The helper transmits aggregate counts without text, tool names or arguments.

The overview gives context remaining, five-hour remaining and weekly remaining identical 20-cell meters. Each cell represents five percentage points. Expired windows show an empty meter and keep the historical percentage in the caption.

Both themes share one reducer and all 33 selectable fields. The large project heading in Shareware Installer uses the recorded directory basename. It is an approximate project name. Its task line uses the last lifecycle event.
