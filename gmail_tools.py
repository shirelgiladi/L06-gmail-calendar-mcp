import base64
import re
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser

from google_api import JsonObject, request

_GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me"
_SUMMARY_HEADERS = ("From", "To", "Subject", "Date")


def search_emails(query: str, max_results: int) -> list[JsonObject]:
    if max_results < 1:
        raise ValueError("max_results must be positive.")

    results = []
    params = {"q": query, "maxResults": min(500, max_results)}
    while len(results) < max_results:
        page = request("GET", f"{_GMAIL}/messages", params=params)
        for item in page.get("messages", [])[:max_results - len(results)]:
            message = _get_message(item["id"], "metadata")
            results.append({
                "id": message["id"],
                "thread_id": message.get("threadId"),
                "snippet": message.get("snippet", ""),
                "headers": {
                    header["name"].lower(): header["value"]
                    for header in message.get("payload", {}).get("headers", [])
                },
            })
        next_page = page.get("nextPageToken")
        if not next_page:
            break
        params["pageToken"] = next_page
    return results


def _get_message(message_id: str, message_format: str) -> JsonObject:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", message_id):
        raise ValueError("Use a Gmail message ID from search_emails.")
    params = {"format": message_format}
    if message_format == "metadata":
        params["metadataHeaders"] = _SUMMARY_HEADERS
    return request("GET", f"{_GMAIL}/messages/{message_id}", params=params)


def _body(message: EmailMessage, subtype: str) -> str | None:
    part = message.get_body(preferencelist=(subtype,))
    if part is None:
        return None
    try:
        return part.get_content(errors="replace")
    except LookupError:
        return part.get_payload(decode=True).decode("utf-8", errors="replace")


def read_email(message_id: str) -> JsonObject:
    data = _get_message(message_id, "raw")
    raw = data["raw"]
    try:
        message = BytesParser(policy=policy.default).parsebytes(
            base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        )
        return {
            "id": data["id"],
            "thread_id": data.get("threadId"),
            "headers": {
                name.lower(): [str(value) for value in message.get_all(name, [])]
                for name in (*_SUMMARY_HEADERS, "Cc", "Reply-To")
            },
            "text": _body(message, "plain"),
            "html": _body(message, "html"),
        }
    except (ValueError, TypeError):
        raise RuntimeError("The Gmail message could not be decoded.") from None


def create_draft(to: str, subject: str, body: str) -> JsonObject:
    if not to.strip():
        raise ValueError("Provide at least one draft recipient.")
    message = EmailMessage(policy=policy.SMTP)
    try:
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
    except (ValueError, TypeError):
        raise ValueError("The draft recipient, subject, or body is invalid.") from None
    draft = request("POST", f"{_GMAIL}/drafts", json={"message": {"raw": raw}})
    return {"draft_id": draft["id"], "message_id": draft.get("message", {}).get("id")}
