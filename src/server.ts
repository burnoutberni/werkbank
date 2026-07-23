import express from "express";
import cors from "cors";
import rateLimit from "express-rate-limit";
import { randomUUID } from "node:crypto";
import path from "node:path";
import { openDb } from "./db";
import { idempotencyKey, nextRuns, scheduleSummary, validateSchedule } from "./schedule";
import { listTasks } from "./tasks";
import { buildDockerRunCommand } from "./sandbox";

const app = express();
app.use(cors());
app.use(express.json({ limit: "1mb" }));
app.use(
  "/api",
  rateLimit({
    windowMs: 60_000,
    limit: 120,
    standardHeaders: "draft-8",
    legacyHeaders: false
  })
);

const repoRoot = process.cwd();
const db = openDb(repoRoot);

app.get("/api/dashboard", (_req, res) => {
  const tasks = listTasks(repoRoot);
  const now = new Date();
  const scheduled = tasks
    .flatMap((t) => t.triggers.map((trigger) => ({ taskId: t.id, next: nextRuns(trigger as any, now, 1)[0] })))
    .filter((x) => x.next)
    .sort((a, b) => +a.next! - +b.next!);

  const recentRuns = db
    .prepare("SELECT id, task_id as taskId, status, created_at as createdAt FROM runs ORDER BY created_at DESC LIMIT 20")
    .all();

  const inbox = db
    .prepare("SELECT id, task_id as taskId, run_id as runId, type, content, resolved, created_at as createdAt FROM inbox ORDER BY created_at DESC LIMIT 20")
    .all();

  res.json({
    tasks,
    upcomingRuns: scheduled.map((s) => ({ taskId: s.taskId, nextRunAt: s.next!.toISOString() })),
    recentRuns,
    inbox
  });
});

app.get("/api/tasks", (_req, res) => {
  const tasks = listTasks(repoRoot).map((task) => ({
    ...task,
    scheduleSummaries: task.triggers.map((t) => scheduleSummary(t as any)),
    scheduleErrors: task.triggers.flatMap((t) => validateSchedule(t as any))
  }));
  res.json(tasks);
});

app.post("/api/tasks/:taskId/runs", (req, res) => {
  const task = listTasks(repoRoot).find((t) => t.id === req.params.taskId);
  if (!task) return res.status(404).json({ error: "Task not found" });

  const occurrence = req.body?.occurrence ? new Date(req.body.occurrence) : new Date();
  const runId = randomUUID();
  const trigger = req.body?.triggerType ?? "manual";
  const idem = trigger === "time" ? idempotencyKey(task.id, occurrence) : null;

  try {
    db.prepare(
      `INSERT INTO runs(id, task_id, status, trigger_type, idempotency_key, created_at, updated_at, output_json)
       VALUES(?, ?, ?, ?, ?, ?, ?, ?)`
    ).run(runId, task.id, "queued", trigger, idem, new Date().toISOString(), new Date().toISOString(), null);
  } catch {
    return res.status(409).json({ error: "Duplicate scheduled occurrence", idempotencyKey: idem });
  }

  const command = buildDockerRunCommand(path.join(repoRoot, "tasks", task.id), task, runId);
  res.status(202).json({ runId, sandboxCommandPreview: command });
});

app.get("/api/runs", (_req, res) => {
  const runs = db.prepare("SELECT * FROM runs ORDER BY created_at DESC").all();
  res.json(runs);
});

app.get("/api/events", (req, res) => {
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache");
  res.setHeader("Connection", "keep-alive");

  const timer = setInterval(() => {
    const snapshot = {
      at: new Date().toISOString(),
      runsQueued: db.prepare("SELECT count(*) as c FROM runs WHERE status = 'queued'").get()
    };
    res.write(`data: ${JSON.stringify(snapshot)}\n\n`);
  }, 2000);

  req.on("close", () => {
    clearInterval(timer);
    res.end();
  });
});

if (require.main === module) {
  const port = Number(process.env.PORT ?? 3000);
  app.listen(port, () => {
    console.log(`Werkbank API listening on http://localhost:${port}`);
  });
}

export { app };
