from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from google_api import JsonObject, request

_CALENDAR = "https://www.googleapis.com/calendar/v3"
_EVENTS = f"{_CALENDAR}/calendars/primary/events"
_JERUSALEM = ZoneInfo("Asia/Jerusalem")


def list_events(days_ahead: int) -> list[JsonObject]:
    if days_ahead < 1:
        raise ValueError("days_ahead must be positive.")
    now = datetime.now(_JERUSALEM).replace(microsecond=0)
    try:
        until = now + timedelta(days=days_ahead)
    except OverflowError:
        raise ValueError("days_ahead is too large.") from None

    params = {
        "timeMin": now.isoformat(),
        "timeMax": until.isoformat(),
        "timeZone": _JERUSALEM.key,
        "singleEvents": "true",
        "orderBy": "startTime",
    }
    events = []
    while True:
        page = request("GET", _EVENTS, params=params)
        events.extend(_event_summary(event) for event in page.get("items", []))
        next_page = page.get("nextPageToken")
        if not next_page:
            return events
        params["pageToken"] = next_page


def find_free_slots(day: str, duration_minutes: int) -> list[JsonObject]:
    if duration_minutes < 1:
        raise ValueError("duration_minutes must be positive.")
    try:
        selected = date.fromisoformat(day)
        if day != selected.isoformat():
            raise ValueError
        start = datetime.combine(selected, time.min, _JERUSALEM).astimezone(UTC)
        end = datetime.combine(selected + timedelta(days=1), time.min, _JERUSALEM).astimezone(UTC)
    except (ValueError, OverflowError):
        raise ValueError("Use a valid YYYY-MM-DD date.") from None

    if duration_minutes > (end - start).total_seconds() / 60:
        return []
    minimum = timedelta(minutes=duration_minutes)
    data = request("POST", f"{_CALENDAR}/freeBusy", json={
        "timeMin": start.isoformat(),
        "timeMax": end.isoformat(),
        "timeZone": _JERUSALEM.key,
        "items": [{"id": "primary"}],
    })
    calendars = data.get("calendars", {})
    # Google can use the resolved calendar ID as the response key.
    if len(calendars) != 1:
        raise RuntimeError("Google did not return availability for the primary calendar.")
    calendar = next(iter(calendars.values()))
    if calendar.get("errors"):
        raise RuntimeError("Google could not determine primary calendar availability.")

    busy = sorted(
        (datetime.fromisoformat(block["start"]).astimezone(UTC),
         datetime.fromisoformat(block["end"]).astimezone(UTC))
        for block in calendar.get("busy", [])
    )
    free = []
    cursor = start
    for busy_start, busy_end in busy:
        gap_end = min(busy_start, end)
        if gap_end - cursor >= minimum:
            free.append(_local_interval(cursor, gap_end))
        cursor = max(cursor, busy_end)
        if cursor >= end:
            break
    if end - cursor >= minimum:
        free.append(_local_interval(cursor, end))
    return free


def _local_interval(start: datetime, end: datetime) -> JsonObject:
    return {
        "start": start.astimezone(_JERUSALEM).isoformat(),
        "end": end.astimezone(_JERUSALEM).isoformat(),
    }


def _parse_event_time(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
        if len(value) < 16 or value[10] not in ("T", " "):
            raise ValueError
    except ValueError:
        raise ValueError(f"{field} must be an ISO 8601 date and time.") from None

    if parsed.tzinfo is None:
        local = parsed.replace(tzinfo=_JERUSALEM, fold=0)
        if local.utcoffset() != local.replace(fold=1).utcoffset():
            raise ValueError(f"Include an explicit UTC offset for {field} at a daylight-saving transition.")
        return local
    return parsed.astimezone(_JERUSALEM)


def _event_summary(event: JsonObject) -> JsonObject:
    return {
        "id": event["id"],
        "title": event.get("summary", ""),
        "start": event.get("start"),
        "end": event.get("end"),
        "description": event.get("description", ""),
        "html_link": event.get("htmlLink"),
    }


def create_event(title: str, start: str, end: str, description: str) -> JsonObject:
    if not title.strip():
        raise ValueError("Provide an event title.")
    starts_at = _parse_event_time(start, "start")
    ends_at = _parse_event_time(end, "end")
    if ends_at.astimezone(UTC) <= starts_at.astimezone(UTC):
        raise ValueError("end must be after start.")
    event = request("POST", _EVENTS, params={"sendUpdates": "none"}, json={
        "summary": title,
        "description": description,
        "start": {"dateTime": starts_at.isoformat(), "timeZone": _JERUSALEM.key},
        "end": {"dateTime": ends_at.isoformat(), "timeZone": _JERUSALEM.key},
        "reminders": {"useDefault": False},
    })
    return _event_summary(event)
