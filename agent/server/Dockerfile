FROM python:3.12-slim@sha256:9db172e2d26d5b4d99b5d4f2c885afd9f5041b206f845aecd6981467ee98a2a8

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/agent/server

WORKDIR /app

RUN useradd --system --uid 10001 --home /nonexistent --shell /usr/sbin/nologin werkbank

COPY pyproject.toml /app/pyproject.toml
COPY agent/server /app/agent/server
RUN pip install --no-cache-dir .


USER 10001:10001
EXPOSE 8765
CMD ["uvicorn", "werkbank.app:app", "--host", "0.0.0.0", "--port", "8765", "--no-access-log"]
