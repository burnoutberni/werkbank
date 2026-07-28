# Werkbank Secrets

Place CalDAV credentials here for local Docker Compose use. This directory is ignored by Git except for this file.

Expected files for the example configuration:

```text
secrets/caldav_private_username
secrets/caldav_private_password
```

Set restrictive permissions:

```bash
chmod 600 secrets/caldav_private_username secrets/caldav_private_password
```

Do not place secrets in `.env`, command-line arguments, logs, issue reports, or committed files.
