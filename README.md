# Werkbank

A local-first web application for creating, testing and running personal automation tools.

## MVP snapshot

This repository now contains a compact TypeScript MVP core with:

- task folder packages under `tasks/<task-id>`;
- task manifest schema validation (`src/taskSchema.ts`);
- structured schedule model and missed-run/idempotency logic (`src/schedule.ts`);
- SQLite-backed run and inbox storage (`src/db.ts`);
- API endpoints for dashboard, tasks, runs and SSE updates (`src/server.ts`);
- Docker sandbox command generation with explicit mounts/limits (`src/sandbox.ts`);
- builder payload redaction boundary (`src/redaction.ts`);
- three demonstration task packages.

## Development

```bash
npm install
npm run test
npm run dev
```

## Architecture decisions

See `/home/runner/work/werkbank/werkbank/docs/architecture.md`.
