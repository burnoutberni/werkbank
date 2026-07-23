import path from "node:path";
import { TaskManifest } from "./taskSchema";

export function buildDockerRunCommand(taskPath: string, task: TaskManifest, runId: string): string[] {
  const image = task.runtime === "python" ? "python:3.12-slim" : "node:22-alpine";
  const args = ["docker", "run", "--rm", "--name", `werkbank-${runId}`, "--cpus", "1", "--memory", "512m", "--network", task.permissions.network.length ? "bridge" : "none", "--read-only", "--user", "1000:1000"];

  args.push("-v", `${taskPath}:/workspace:ro`);
  for (const p of task.storage.persistentPaths) {
    args.push("-v", `${path.join(taskPath, p)}:/state/${p}`);
  }

  args.push("-w", "/workspace", image);
  if (task.runtime === "python") {
    args.push("python", task.entryPoint);
  } else {
    args.push("node", task.entryPoint);
  }

  return args;
}
