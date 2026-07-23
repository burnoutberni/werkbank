import { z } from "zod";

const TimeScheduleSchema = z.discriminatedUnion("type", [
  z.object({ type: z.literal("once"), atIso: z.string() }),
  z.object({ type: z.literal("interval"), everyMinutes: z.number().min(1), startIso: z.string(), endIso: z.string().optional() }),
  z.object({ type: z.literal("daily"), time: z.string(), timezone: z.string(), startDate: z.string(), endDate: z.string().optional() }),
  z.object({
    type: z.literal("weekdays"),
    weekdays: z.array(z.number().min(0).max(6)).nonempty(),
    time: z.string(),
    timezone: z.string(),
    startDate: z.string(),
    endDate: z.string().optional()
  }),
  z.object({
    type: z.literal("monthly"),
    dayOfMonth: z.number().min(1).max(31),
    time: z.string(),
    timezone: z.string(),
    startDate: z.string(),
    endDate: z.string().optional()
  })
]);

export const CanonicalScheduleSchema = z.object({
  triggerType: z.enum(["manual", "time"]),
  time: TimeScheduleSchema.optional(),
  missedRunPolicy: z.enum(["skip", "run_once", "backfill_all"]).optional(),
  maxOccurrences: z.number().min(1).optional()
});
