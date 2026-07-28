# Calendar Program

The calendar program exposes three approved tools:

- `list_calendars` returns configured aliases and display names.
- `preview_calendar_event` validates an event and issues a short-lived confirmation token.
- `create_calendar_event` consumes the token and writes exactly the previewed event to CalDAV.

The implementation is an internal Werkbank library, not a general-purpose script. CalDAV credentials are resolved by the credential broker from declared Docker secrets and are never returned to the model.

Required event fields:

- `title`
- `start` as an absolute ISO 8601 datetime with timezone offset
- `end` as an absolute ISO 8601 datetime with timezone offset
- `timezone`, for example `Europe/Vienna`
- `calendar`, one configured alias such as `personal`, `work`, `wikimedia`, or `activism`

Missing material fields produce a structured clarification request. The tool does not guess dates, years, times, timezones, or calendars.
