# gmail-calendar

A Python MCP server built with the official FastMCP SDK. It serves Gmail and the signed-in account's primary Google Calendar over stdio.

## Run on Windows

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). The project requires Python 3.11 or later, which uv can provision. From PowerShell, run:

```powershell
Set-Location 'C:\biu01\0022'
$env:GOOGLE_PRIVATE_DIR = 'C:\biu01\rmi-private-google-client'
uv run python server.py
```

When launched directly, the server waits for MCP requests on stdin. For an MCP client that accepts a `mcpServers` configuration, use:

```json
{
  "mcpServers": {
    "gmail-calendar": {
      "command": "uv",
      "args": ["--directory", "C:\\biu01\\0022", "run", "python", "server.py"],
      "env": {
        "GOOGLE_PRIVATE_DIR": "C:\\biu01\\rmi-private-google-client"
      }
    }
  }
}
```

Use uv's absolute executable path as `command` if your client does not inherit `PATH`.

## Google credentials

Keep `client_secret-my-google.com.json` and `token.json` in the folder specified by `GOOGLE_PRIVATE_DIR`. The server reads them on the first Google request and refreshes access in memory using the existing refresh token. The files stay in that folder, and the server runs without a browser.

Enable the Gmail and Google Calendar APIs in the OAuth client's Google Cloud project. The saved OAuth grant must permit Gmail search, message reading, and draft creation, plus Calendar event reads, creation, and free/busy queries. For example, the grant can include `gmail.readonly` and `gmail.compose` (or `gmail.modify` for Gmail), plus `calendar.events.owned` and `calendar.freebusy` (or `calendar` for Calendar). These scope names use the `https://www.googleapis.com/auth/` prefix. If the token has expired without a usable refresh token, or lacks the required permissions, renew the grant outside the server and restart it.

## Tools

| Tool | Behavior |
| --- | --- |
| `search_emails(query, max_results)` | Uses Gmail search syntax and returns up to the requested number of message summaries. |
| `read_email(message_id)` | Reads message headers and the plain-text or HTML body where available. |
| `create_draft(to, subject, body)` | Saves a plain-text draft and returns its IDs. Use comma-separated addresses for multiple recipients. |
| `list_events(days_ahead)` | Lists events overlapping the window from now through the same local time that many days ahead. Includes recurring instances and all-day events. |
| `find_free_slots(date, duration_minutes)` | Returns the available windows of at least the requested duration across the whole local date (`YYYY-MM-DD`). |
| `create_event(title, start, end, description)` | Creates an event on the primary calendar without guests or reminders. |

Calendar tools use `Asia/Jerusalem`. For `create_event`, use ISO 8601 timestamps such as `2026-12-01T09:00:00+02:00`. Times without an offset are interpreted in Jerusalem. Supply an explicit offset if the local time falls in a daylight-saving transition. The three numeric arguments accept positive integers.
