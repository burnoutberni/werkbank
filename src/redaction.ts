const SECRET_PATTERNS = [/api[_-]?key/gi, /token/gi, /password/gi, /secret/gi];

export function redactBuilderPayload(payload: unknown): unknown {
  if (typeof payload === "string") {
    let value = payload;
    for (const pattern of SECRET_PATTERNS) {
      value = value.replace(pattern, "[REDACTED]");
    }
    value = value.replace(/\/Users\/[\w.-]+/g, "/Users/[REDACTED]");
    value = value.replace(/\/home\/[\w.-]+/g, "/home/[REDACTED]");
    return value;
  }
  if (Array.isArray(payload)) return payload.map(redactBuilderPayload);
  if (payload && typeof payload === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(payload)) {
      if (SECRET_PATTERNS.some((p) => p.test(k))) {
        out[k] = "[REDACTED]";
      } else {
        out[k] = redactBuilderPayload(v);
      }
    }
    return out;
  }
  return payload;
}
