import json
import logging
import os
from functools import cache
from pathlib import Path
from threading import Lock
from typing import Any

from google.auth.exceptions import GoogleAuthError, RefreshError
from google.auth.transport.requests import AuthorizedSession
from google.oauth2.credentials import Credentials
from requests import RequestException

JsonObject = dict[str, Any]
_session_lock = Lock()


@cache
def _session() -> AuthorizedSession:
    private_dir = os.environ.get("GOOGLE_PRIVATE_DIR")
    if not private_dir:
        raise RuntimeError("Set GOOGLE_PRIVATE_DIR to the Google credentials folder.")

    folder = Path(private_dir)
    try:
        client_file = folder / "client_secret-my-google.com.json"
        client_data = json.loads(client_file.read_text(encoding="utf-8-sig"))
        token_data = json.loads((folder / "token.json").read_text(encoding="utf-8-sig"))
        client = client_data.get("installed") or client_data["web"]
        client_id = client["client_id"]
        client_secret = client["client_secret"]
        refresh_token = token_data["refresh_token"]
        if not all(isinstance(value, str) and value for value in (
            client_id, client_secret, refresh_token
        )) or token_data.get("client_id", client_id) != client_id:
            raise ValueError

        info = {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "token": token_data.get("token"),
            "expiry": token_data.get("expiry"),
        }
        credentials = Credentials.from_authorized_user_info(info)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise RuntimeError(
            "Check that GOOGLE_PRIVATE_DIR contains a matching OAuth client JSON "
            "and a valid token.json with a refresh token."
        ) from None

    # Keep OAuth request and response details out of logs even with SDK tracing enabled.
    logging.getLogger("google.auth.transport.requests").disabled = True
    return AuthorizedSession(credentials, refresh_timeout=30)


def request(method: str, url: str, **kwargs: Any) -> JsonObject:
    try:
        with _session_lock:
            response = _session().request(
                method, url, timeout=30, allow_redirects=False, **kwargs
            )
    except RefreshError:
        raise RuntimeError("Google OAuth refresh failed. Check the token and OAuth grant.") from None
    except (GoogleAuthError, RequestException):
        raise RuntimeError("Could not complete the request to Google.") from None

    if response.status_code in (401, 403):
        raise RuntimeError(
            f"Google denied the request (HTTP {response.status_code}). "
            "Check the OAuth grant and whether the API is enabled."
        )
    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"Google API request failed (HTTP {response.status_code}).")
    try:
        data = response.json()
    except ValueError:
        raise RuntimeError("Google returned an invalid response.") from None
    if not isinstance(data, dict):
        raise RuntimeError("Google returned an invalid response.")
    return data
