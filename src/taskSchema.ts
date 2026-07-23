import { z } from "zod";
import { CanonicalScheduleSchema } from "./validation";

export const TaskManifestSchema = z.object({
  id: z.string().min(3),
  name: z.string().min(1),
  description: z.string().min(1),
  version: z.string(),
  status: z.enum(["draft", "active", "paused", "archived"]),
  triggers: z.array(CanonicalScheduleSchema),
  inputSchema: z.record(z.string(), z.any()),
  outputSchema: z.record(z.string(), z.any()),
  entryPoint: z.string(),
  runtime: z.enum(["python", "typescript"]),
  dependencies: z.array(z.string()).default([]),
  capabilities: z.array(z.string()).default([]),
  permissions: z.object({
    filesystem: z.array(z.string()).default([]),
    network: z.array(z.string()).default([]),
    services: z.array(z.string()).default([])
  }),
  secrets: z.array(z.string()).default([]),
  localModels: z
    .array(
      z.object({
        capability: z.string(),
        minContext: z.number().optional(),
        structuredOutput: z.boolean().default(true)
      })
    )
    .default([]),
  approvals: z.array(z.string()).default([]),
  policies: z.object({
    retry: z.number().min(0).default(0),
    timeoutSeconds: z.number().min(1),
    concurrency: z.number().min(1).default(1),
    missedRun: z.enum(["skip", "run_once", "backfill_all"]).default("skip")
  }),
  storage: z.object({
    persistentPaths: z.array(z.string()).default([])
  }),
  platforms: z.array(z.enum(["linux", "macos"]))
});

export type TaskManifest = z.infer<typeof TaskManifestSchema>;
