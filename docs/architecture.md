# Werkbank MVP architecture

## Decisions

- Stable core is TypeScript (`src/*`), generated tools are isolated under `tasks/<task-id>`.
- Task source remains plain files for direct editing and Git workflows.
- SQLite (`werkbank.db`) stores run history and inbox state.
- Canonical schedule is structured JSON, not cron.
- Missed-run policy and idempotency keys are first-class scheduler concerns.
- Generated code runs in Docker with explicit mounts, limits and non-root execution.
- Builder boundary is enforced via payload redaction in `src/redaction.ts`; production data/secret values are excluded.

## Security limitations and trade-offs

- Docker command is currently previewed and queued by the API; asynchronous worker execution and seccomp profiles are pending.
- Timezone handling is UTC-first in this MVP to avoid ambiguous local DST errors; richer timezone logic is a follow-up.
- Network permissions are reduced to `none` vs `bridge` in command generation; allowlist egress enforcement should be added in a dedicated proxy/container profile.

## Data model

- `runs`: immutable execution attempts with unique idempotency key per scheduled occurrence.
- `inbox`: user-facing prompts, approvals, failures, and outputs requiring review.

## Incremental path

1. Expand worker process to execute and stream structured steps.
2. Add richer lifecycle/version tables and rollback checkpoints.
3. Add full builder adapter interface and redacted transcript store.
4. Expand frontend from static wireframe to live route-based UI.
