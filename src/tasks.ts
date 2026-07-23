import fs from "node:fs";
import path from "node:path";
import YAML from "yaml";
import { TaskManifest, TaskManifestSchema } from "./taskSchema";

export function discoverTaskFolders(repoRoot: string): string[] {
  const base = path.join(repoRoot, "tasks");
  if (!fs.existsSync(base)) return [];
  return fs
    .readdirSync(base, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => path.join(base, d.name));
}

export function loadManifest(taskFolder: string): TaskManifest {
  const manifestPath = path.join(taskFolder, "task.yaml");
  const raw = fs.readFileSync(manifestPath, "utf8");
  const parsed = YAML.parse(raw);
  return TaskManifestSchema.parse(parsed);
}

export function listTasks(repoRoot: string): TaskManifest[] {
  return discoverTaskFolders(repoRoot).map(loadManifest);
}
