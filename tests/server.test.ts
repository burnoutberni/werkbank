import request from "supertest";
import { describe, expect, it } from "vitest";
import { app } from "../src/server";

describe("server", () => {
  it("lists tasks", async () => {
    const res = await request(app).get("/api/tasks");
    expect(res.status).toBe(200);
    expect(res.body.length).toBeGreaterThanOrEqual(3);
  });

  it("prevents duplicate scheduled occurrences", async () => {
    const occurrence = new Date(Date.now() + 60000).toISOString();
    const payload = { triggerType: "time", occurrence };
    const first = await request(app).post("/api/tasks/deterministic-heartbeat/runs").send(payload);
    const second = await request(app).post("/api/tasks/deterministic-heartbeat/runs").send(payload);

    expect(first.status).toBe(202);
    expect(second.status).toBe(409);
  });
});
