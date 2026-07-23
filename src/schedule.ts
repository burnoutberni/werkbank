export type MissedRunPolicy = "skip" | "run_once" | "backfill_all";

export type TimeSchedule =
  | { type: "once"; atIso: string }
  | { type: "interval"; everyMinutes: number; startIso: string; endIso?: string }
  | { type: "daily"; time: string; timezone: string; startDate: string; endDate?: string }
  | { type: "weekdays"; weekdays: number[]; time: string; timezone: string; startDate: string; endDate?: string }
  | { type: "monthly"; dayOfMonth: number; time: string; timezone: string; startDate: string; endDate?: string };

export type CanonicalSchedule = {
  triggerType: "manual" | "time";
  time?: TimeSchedule;
  missedRunPolicy?: MissedRunPolicy;
  maxOccurrences?: number;
};

function parseTime(time: string): [number, number] {
  const [h, m] = time.split(":").map(Number);
  if (!Number.isInteger(h) || !Number.isInteger(m) || h < 0 || h > 23 || m < 0 || m > 59) {
    throw new Error(`Invalid time ${time}`);
  }
  return [h, m];
}

function atUtcDate(date: string, time: string): Date {
  const [h, m] = parseTime(time);
  const d = new Date(`${date}T00:00:00.000Z`);
  d.setUTCHours(h, m, 0, 0);
  return d;
}

export function scheduleSummary(s: CanonicalSchedule): string {
  if (s.triggerType === "manual") return "Manual run only";
  if (!s.time) return "Invalid schedule";
  switch (s.time.type) {
    case "once":
      return `Runs once at ${s.time.atIso}`;
    case "interval":
      return `Runs every ${s.time.everyMinutes} minute(s) from ${s.time.startIso}`;
    case "daily":
      return `Runs daily at ${s.time.time} (${s.time.timezone})`;
    case "weekdays":
      return `Runs on weekdays ${s.time.weekdays.join(",")} at ${s.time.time} (${s.time.timezone})`;
    case "monthly":
      return `Runs monthly on day ${s.time.dayOfMonth} at ${s.time.time} (${s.time.timezone})`;
  }
}

export function validateSchedule(s: CanonicalSchedule): string[] {
  const errors: string[] = [];
  if (s.triggerType === "time" && !s.time) errors.push("Time trigger requires a time schedule");
  if (s.time?.type === "interval" && s.time.everyMinutes < 1) {
    errors.push("Interval must be >= 1 minute");
  }
  if (s.time?.type === "monthly" && (s.time.dayOfMonth < 1 || s.time.dayOfMonth > 31)) {
    errors.push("Monthly day must be between 1 and 31");
  }
  if (s.time?.type === "weekdays" && s.time.weekdays.some((w) => w < 0 || w > 6)) {
    errors.push("Weekdays must be 0..6");
  }
  if (s.maxOccurrences !== undefined && s.maxOccurrences < 1) {
    errors.push("maxOccurrences must be positive");
  }
  return errors;
}

export function nextRuns(schedule: CanonicalSchedule, from: Date, count = 5): Date[] {
  if (schedule.triggerType !== "time" || !schedule.time) return [];
  const t = schedule.time;
  const out: Date[] = [];

  if (t.type === "once") {
    const run = new Date(t.atIso);
    return run > from ? [run] : [];
  }

  if (t.type === "interval") {
    let current = new Date(t.startIso);
    while (current <= from) current = new Date(current.getTime() + t.everyMinutes * 60000);
    while (out.length < count) {
      if (t.endIso && current > new Date(t.endIso)) break;
      out.push(new Date(current));
      current = new Date(current.getTime() + t.everyMinutes * 60000);
    }
    return out;
  }

  let cursor = new Date(from);
  cursor.setUTCSeconds(0, 0);
  cursor = new Date(cursor.getTime() + 60000);

  while (out.length < count) {
    const datePart = cursor.toISOString().slice(0, 10);
    const daily = atUtcDate(datePart, t.time);

    let match = false;
    if (t.type === "daily") {
      match = daily >= cursor;
    } else if (t.type === "weekdays") {
      const wd = daily.getUTCDay();
      match = daily >= cursor && t.weekdays.includes(wd);
    } else if (t.type === "monthly") {
      match = daily >= cursor && daily.getUTCDate() === t.dayOfMonth;
    }

    if (match) {
      if (daily >= new Date(`${t.startDate}T00:00:00.000Z`) && (!t.endDate || daily <= new Date(`${t.endDate}T23:59:59.999Z`))) {
        out.push(daily);
      }
    }

    cursor = new Date(cursor.getTime() + 86400000);
  }

  return out;
}

export function dueOccurrences(
  schedule: CanonicalSchedule,
  lastSeen: Date,
  now: Date
): Date[] {
  if (schedule.triggerType !== "time") return [];
  const policy = schedule.missedRunPolicy ?? "skip";
  const upcoming = nextRuns(schedule, new Date(lastSeen.getTime() - 60000), 500).filter((d) => d > lastSeen && d <= now);
  if (upcoming.length === 0) return [];
  if (policy === "skip") return [upcoming[upcoming.length - 1]];
  if (policy === "run_once") return [upcoming[0]];
  return upcoming;
}

export function idempotencyKey(taskId: string, occurrence: Date): string {
  return `${taskId}:${occurrence.toISOString()}`;
}
