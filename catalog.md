# Werkbank Program Catalog

This catalog is documentation for humans and models. It is not a security boundary. The Werkbank registry only loads explicitly enabled `manifest.yaml` files and the tool server enforces permissions, confirmations, timeouts, working directories, and declared secrets.

## Calendar

### list_calendars

Lists configured writable calendar aliases and display names. It never returns CalDAV credentials, authorization headers, secret paths, or raw server responses.

### preview_calendar_event

Validates a proposed calendar event and returns a short-lived confirmation token. Required fields are title, absolute start time with timezone, end time or duration, and a configured calendar alias. The tool returns clarification requests instead of guessing materially missing dates, years, times, timezones, or calendars.

### create_calendar_event

Creates exactly the event previously previewed and confirmed. It accepts only a confirmation token and cannot accept a fresh arbitrary event payload.
