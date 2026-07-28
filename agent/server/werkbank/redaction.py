from __future__ import annotations

import re

AUTH_RE = re.compile(r"(authorization|password|token|secret|bearer)[:=]\s*[^\s,;]+", re.I)


def sanitize_error(exc: BaseException | str) -> str:
    text = str(exc)
    text = AUTH_RE.sub(r"\1=<redacted>", text)
    if len(text) > 500:
        text = text[:500] + "..."
    return text


def public_error(category: str, message: str) -> dict[str, str]:
    return {"category": category, "message": sanitize_error(message)}
