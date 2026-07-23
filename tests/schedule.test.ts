import { describe, expect, it } from "vitest";
import { dueOccurrences, idempotencyKey, nextRuns, validateSchedule } from "../src/schedule";

describe("schedule", () => {
  it("validates impossible intervals", () => {
    const errors = validateSchedule({
      triggerType: "time",
      time: { type: "interval", everyMinutes: 0, startIso: "2026-01-01T00:00:00.000Z" }
    });
    expect(errors).toContain("Interval must be >= 1 minute");
  });

  it("computes next interval runs", () => {
    const runs = nextRuns(
      {
        triggerType: "time",
        time: { type: "interval", everyMinutes: 30, startIso: "2026-01-01T00:00:00.000Z" }
      },
      new Date("2026-01-01T01:01:00.000Z"),
      2
    );

    expect(runs.map((r) => r.toISOString())).toEqual([
      "2026-01-01T01:30:00.000Z",
      "2026-01-01T02:00:00.000Z"
    ]);
  });

  it("applies missed-run policies", () => {
    const schedule = {
      triggerType: "time" as const,
      time: { type: "interval" as const, everyMinutes: 60, startIso: "2026-01-01T00:00:00.000Z" }
    };

    const backfill = dueOccurrences(
      { ...schedule, missedRunPolicy: "backfill_all" as const },
      new Date("2026-01-01T00:00:00.000Z"),
      new Date("2026-01-01T03:15:00.000Z")
    );

    const runOnce = dueOccurrences(
      { ...schedule, missedRunPolicy: "run_once" as const },
      new Date("2026-01-01T00:00:00.000Z"),
      new Date("2026-01-01T03:15:00.000Z")
    );

    expect(backfill).toHaveLength(3);
    expect(runOnce).toHaveLength(1);
    expect(idempotencyKey("t1", backfill[0])).toBe("t1:2026-01-01T01:00:00.000Z");
  });
});
