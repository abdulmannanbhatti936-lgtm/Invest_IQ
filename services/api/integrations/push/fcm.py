"""
Web push through Firebase Cloud Messaging, HTTP v1 API (Architecture.md §3, Phase 7). The
service account file is read only through FIREBASE_SERVICE_ACCOUNT_FILE (outside the repo);
google-auth turns it into a short-lived OAuth token. Messages are data-only, so the app's
service worker (apps/web/public/push-sw.js) shows them with the same text in both languages.
A failure never raises: the caller records it and the in-app note stays.

Signing in to Google takes about 1.8 s (measured 2026-12-05), so the worker signs in when it
starts and a background thread refreshes the token before it expires (`keep_signed_in`); the
first push after a restart no longer pays for it. If that sign-in fails, the push signs in
itself when it is sent, as before.
"""

import datetime
import logging
import threading

import httpx

from core.config import settings
from integrations.push.base import PushMessage, PushResult

logger = logging.getLogger(__name__)

SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
SEND_URL = "https://fcm.googleapis.com/v1/projects/{project}/messages:send"
CONNECT_TIMEOUT_S = 3.0
READ_TIMEOUT_S = 5.0
# A push older than a day is no longer timely; FCM drops it instead of delivering it late
TTL_SECONDS = 86_400
TOKEN_GONE_CODES = {"UNREGISTERED"}
# The keep-signed-in thread refreshes this long before the token expires; a push refreshes
# first when its token has less than SEND_MARGIN left
REFRESH_MARGIN = datetime.timedelta(minutes=5)
SEND_MARGIN = datetime.timedelta(minutes=1)
SIGN_IN_RETRY_S = 60.0
# Its own reference, so tests can block FCM without touching the LLM adapters' httpx.post
send_request = httpx.post


class FcmWebChannel:
    platform = "web"

    def __init__(self) -> None:
        self._credentials = None
        self._lock = threading.Lock()
        self._keeper: threading.Thread | None = None
        self._stop = threading.Event()

    def unavailable_reason(self) -> str | None:
        return settings.push_unavailable_reason()

    def _expires_within(self, margin: datetime.timedelta) -> bool:
        credentials = self._credentials
        if credentials is None or not credentials.valid or credentials.expiry is None:
            return True
        # google-auth keeps the expiry as a naive UTC datetime
        now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
        return credentials.expiry - now < margin

    def _access(self, margin: datetime.timedelta = SEND_MARGIN) -> tuple[str, str]:
        from google.auth.transport.requests import Request
        from google.oauth2 import service_account

        with self._lock:
            if self._credentials is None:
                self._credentials = service_account.Credentials.from_service_account_file(
                    settings.FIREBASE_SERVICE_ACCOUNT_FILE, scopes=[SCOPE]
                )
            if self._expires_within(margin):
                self._credentials.refresh(Request())
            return self._credentials.token, self._credentials.project_id

    def _seconds_until_refresh(self) -> float:
        expiry = self._credentials.expiry
        now = datetime.datetime.now(datetime.UTC).replace(tzinfo=None)
        return max((expiry - now - REFRESH_MARGIN).total_seconds(), SIGN_IN_RETRY_S)

    def _keep_signed_in(self) -> None:
        while True:
            try:
                self._access(REFRESH_MARGIN)
                wait = self._seconds_until_refresh()
                logger.info("FCM signed in; next refresh in %.0f min", wait / 60)
            except Exception as e:
                # Never log the file path or the key; pushes still sign in when they are sent
                logger.warning(
                    "FCM sign-in failed (%s); retrying in %.0f s, pushes sign in when sent",
                    type(e).__name__,
                    SIGN_IN_RETRY_S,
                )
                wait = SIGN_IN_RETRY_S
            if self._stop.wait(wait):
                return

    def keep_signed_in(self) -> bool:
        """
        Signs in now and keeps the token fresh, on a daemon thread so the caller (the worker
        starting up) never waits for Google. False when push is not configured or it already runs.
        """
        if self.unavailable_reason() is not None:
            return False
        if self._keeper is not None and self._keeper.is_alive():
            return False
        self._stop.clear()
        self._keeper = threading.Thread(
            target=self._keep_signed_in, name="fcm-keep-signed-in", daemon=True
        )
        self._keeper.start()
        return True

    def stop_keeping_signed_in(self) -> None:
        self._stop.set()
        if self._keeper is not None:
            self._keeper.join(timeout=5)

    def send(self, token: str, message: PushMessage) -> PushResult:
        try:
            access_token, project = self._access()
        except Exception as e:
            # Never log the file path or the key; the exception type is enough to act on
            logger.error("FCM sign-in failed: %s", type(e).__name__)
            return PushResult(False, detail=f"auth_failed:{type(e).__name__}")

        body = {
            "message": {
                "token": token,
                "data": {
                    **message.data,
                    "title": message.title,
                    "body": message.body,
                    "link": message.link,
                    "tag": message.tag,
                },
                "webpush": {"headers": {"Urgency": "high", "TTL": str(TTL_SECONDS)}},
            }
        }
        try:
            response = send_request(
                SEND_URL.format(project=project),
                json=body,
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=httpx.Timeout(READ_TIMEOUT_S, connect=CONNECT_TIMEOUT_S),
            )
        except httpx.HTTPError as e:
            return PushResult(False, detail=f"network:{type(e).__name__}")
        if response.status_code == 200:
            return PushResult(True)
        return PushResult(
            False,
            token_invalid=response.status_code == 404 or _error_code(response) in TOKEN_GONE_CODES,
            detail=f"http_{response.status_code}:{_error_code(response) or 'unknown'}",
        )


def _error_code(response: httpx.Response) -> str | None:
    try:
        details = response.json()["error"].get("details", [])
    except (ValueError, KeyError, AttributeError):
        return None
    for detail in details:
        if isinstance(detail, dict) and detail.get("errorCode"):
            return detail["errorCode"]
    return None
