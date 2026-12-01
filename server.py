from mcp.server.fastmcp import FastMCP

import calendar_tools
import gmail_tools
from google_api import JsonObject

mcp = FastMCP("gmail-calendar")


@mcp.tool()
def search_emails(query: str, max_results: int) -> list[JsonObject]:
    """Search Gmail and return up to max_results message summaries."""
    return gmail_tools.search_emails(query, max_results)


@mcp.tool()
def read_email(message_id: str) -> JsonObject:
    """Read a Gmail message's headers and body by its message ID."""
    return gmail_tools.read_email(message_id)


@mcp.tool()
def create_draft(to: str, subject: str, body: str) -> JsonObject:
    """Save a plain-text Gmail draft for the given recipients."""
    return gmail_tools.create_draft(to, subject, body)


@mcp.tool()
def list_events(days_ahead: int) -> list[JsonObject]:
    """List primary calendar events over the next days in Asia/Jerusalem."""
    return calendar_tools.list_events(days_ahead)


@mcp.tool()
def find_free_slots(date: str, duration_minutes: int) -> list[JsonObject]:
    """Find primary calendar gaps on a YYYY-MM-DD date that fit the duration."""
    return calendar_tools.find_free_slots(date, duration_minutes)


@mcp.tool()
def create_event(title: str, start: str, end: str, description: str) -> JsonObject:
    """Create a primary calendar event with ISO 8601 start and end times."""
    return calendar_tools.create_event(title, start, end, description)


if __name__ == "__main__":
    mcp.run(transport="stdio")
