# Werkbank

Werkbank is a local-first AI assistant stack for macOS. It runs Ollama natively for Apple Silicon and Metal acceleration, and runs Open WebUI, SearXNG, and a purpose-built local tool server through Docker Compose.

The first supported workflow is calendar creation from pasted event text: the model extracts an event, previews it through a safe tool, asks for confirmation, and creates exactly the previewed event in a configured CalDAV calendar.

## Prerequisites

- macOS, preferably Apple Silicon.
- Docker Desktop or another Docker Compose-compatible runtime.
- Ollama installed natively from `https://ollama.com/download`.
- A CalDAV account with application-specific password or scoped token support where available.
- Python 3.12 if you want to run tests locally outside Docker.

Ollama is intentionally not containerized. Containers reach it at `http://host.docker.internal:11434`.

## Quick Start

```bash
cp .env.example .env
cp config/calendars.example.yaml config/calendars.yaml
mkdir -p secrets
printf 'your-caldav-username' > secrets/caldav_private_username
printf 'your-caldav-app-password' > secrets/caldav_private_password
chmod 600 secrets/caldav_private_username secrets/caldav_private_password
./bin/werkbank doctor
./bin/werkbank up
```

Open WebUI will be printed after startup, normally `http://localhost:3000`.

## CLI

```bash
./bin/werkbank up
./bin/werkbank down
./bin/werkbank status
./bin/werkbank logs
./bin/werkbank doctor
```

`up` verifies Docker and Ollama, starts native Ollama if needed, waits for `http://localhost:11434`, pulls the configured model if missing, verifies required secret files and permissions, starts Docker Compose, waits for health checks, and prints the Open WebUI URL.

`doctor` verifies required tools, `config/calendars.yaml`, and secret file permissions without printing secret contents.

## Ollama Model

Configure the model in `.env`:

```dotenv
OLLAMA_MODEL=qwen3.5:9b
OLLAMA_BASE_URL=http://host.docker.internal:11434
OPEN_WEBUI_PORT=3000
WERKBANK_PORT=8765
DEFAULT_TIMEZONE=Europe/Vienna
```

Do not put credentials in `.env`.

Model choice depends on memory. As a rough guide, use small 3B to 4B models on 8 GB systems, 7B to 9B models on 16 GB systems, and larger models only when you have enough unified memory for the quantization you choose. If startup or inference is slow, pick a smaller quantized model.

## Open WebUI

Open WebUI is exposed only on localhost and persists data in the named Docker volume `open-webui-data`.

It is configured to use native Ollama via `OLLAMA_BASE_URL` and SearXNG as the web search provider. The Werkbank tool server exposes an HTTP MCP-compatible endpoint at:

```text
http://werkbank:8765/mcp
```

If your Open WebUI version requires manual MCP server registration, add that URL in the admin/tool settings. From the host, the same endpoint is available at `http://localhost:8765/mcp`.

## SearXNG

SearXNG runs only inside the Compose network and is not publicly exposed. The initial configuration enables conservative engines such as DuckDuckGo, Wikipedia, and Wikidata. Public search engines may rate-limit, block, or degrade automated requests; adjust `searxng/settings.yml` if you need different engines.

There is no Valkey dependency in this MVP.

## CalDAV Configuration

Copy the example and edit aliases and collection URLs:

```bash
cp config/calendars.example.yaml config/calendars.yaml
```

Example:

```yaml
accounts:
  private:
    server_url: https://caldav.example.org/
    secret: caldav_private

calendars:
  personal:
    account: private
    display_name: Personal
    collection_url: /dav/calendars/bernhard/personal/
```

Calendar aliases are non-secret and may be shown to the model. Usernames, passwords, application passwords, bearer tokens, authorization headers, raw secret paths, and authenticated dumps must never be exposed to the model.

Werkbank uses CalDAV exclusively. It does not use EventKit, AppleScript, or Apple Calendar automation.

Plain HTTP CalDAV is refused except for explicit localhost test servers. Requests are restricted to configured origins and redirects are not followed.

## Secret Provisioning

The default Docker Compose setup mounts secrets read-only into only the Werkbank tool server:

```text
secrets/caldav_private_username
secrets/caldav_private_password
```

Set `0600` permissions:

```bash
chmod 600 secrets/caldav_private_username secrets/caldav_private_password
```

The `secrets/` directory is ignored by Git except for `secrets/README.md`. Secret values are not passed in command-line arguments, MCP schemas, tool responses, audit records, health checks, or debug logs.

Prefer application-specific passwords or scoped tokens supported by your CalDAV provider. Rotate credentials by replacing the secret files, fixing permissions, and restarting Werkbank.

## Optional Keychain Workflow

For local development, you can store CalDAV credentials in macOS Keychain and materialize them into `secrets/` immediately before startup with restrictive permissions. Delete the files after shutdown if you do not want persistent filesystem secrets. The current CLI verifies filesystem secrets but does not automatically read Keychain values.

## Calendar Discovery

Use your CalDAV provider documentation or a dedicated CalDAV client to find collection URLs. Configure only trusted collection URLs in `config/calendars.yaml`. Werkbank rejects aliases and collection URLs not present in trusted configuration.

## Calendar Tool Flow

1. The model extracts an event from pasted text.
2. It calls `list_calendars` if the correct calendar is unclear.
3. It calls `preview_calendar_event` with title, absolute start and end time, timezone, calendar alias, location, and description.
4. Werkbank validates the event and returns a short-lived confirmation token.
5. The user explicitly confirms.
6. The model calls `create_calendar_event` with only the confirmation token.
7. Werkbank creates exactly the previewed event and returns a stable identifier and summary.

`create_calendar_event` does not accept a fresh event payload, so the created event cannot differ from the preview.

## Adding Programs

Each approved program lives under `programs/` and must include:

- `README.md`
- `manifest.yaml`
- an implementation
- tests
- explicit `enabled` or `disabled` status
- declared arguments, permissions, confirmation policy, timeout, restricted working directory, and allowed named secrets

The registry loads only explicitly enabled manifests. `catalog.md` documents available programs, but enforcement happens in the structured registry and tool server.

Operational mode executes only approved enabled tools. Development mode is reserved for future tool creation inside a dedicated development directory; new tools must remain disabled until manually approved and must not receive production CalDAV secrets by default.

## Security Model

- No arbitrary shell tool is exposed to the model.
- Pasted text, websites, emails, calendar content, and search results are untrusted input.
- Commands embedded in pasted content are never executed.
- No Docker socket is mounted.
- The home directory is not mounted.
- Services bind to localhost by default.
- SearXNG is internal-only.
- Open WebUI and SearXNG do not receive CalDAV secrets.
- External writes require confirmation.
- Confirmation tokens contain no credentials and are stored as opaque server-side state.
- Audit logs are append-only JSON lines and omit event descriptions by default.
- Authentication data is redacted from public errors.

Audit records include tool name, operation type, timestamp, success or failure, calendar alias where relevant, sanitized error category, and event identifier where available.

## Tests

Install test dependencies and run:

```bash
python -m pip install -e '.[test]'
pytest
```

The test suite covers manifest validation, registry loading, path traversal, calendar validation, confirmation tokens, tamper-resistant creation, server integration, mocked CalDAV errors, redirect/origin rejection, Compose secret isolation, and secret redaction checks. Do not run destructive tests against a real calendar account.

An optional dedicated test CalDAV server can be added later under a Compose profile; production credentials should not be used for integration testing.

## Backup And Reset

- Open WebUI data is in Docker volume `open-webui-data`.
- Local audit logs are in `logs/` and are ignored by Git.
- Workspace runtime files are in `workspace/` and are ignored by Git except `.gitkeep` files.
- Secrets are in `secrets/` and ignored by Git.

Reset containers while preserving volumes:

```bash
./bin/werkbank down
./bin/werkbank up
```

Remove Open WebUI data only if you intentionally want a clean UI state:

```bash
docker volume rm werkbank_open-webui-data
```

## Troubleshooting

- If Docker checks fail, start Docker Desktop and rerun `./bin/werkbank doctor`.
- If Ollama checks fail, install Ollama or run `ollama serve` manually.
- If model pull fails, choose a smaller or valid model in `.env`.
- If secrets fail validation, create the missing files and run `chmod 600 secrets/caldav_private_username secrets/caldav_private_password`.
- If CalDAV authentication fails, rotate the application password and verify the account `server_url`.
- If event creation fails with conflict or permission errors, verify the configured collection URL is writable.
- If web search is sparse, the selected public engines may be rate-limiting SearXNG.
