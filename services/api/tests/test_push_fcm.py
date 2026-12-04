"""
Phase 7: the FCM web push channel, with the HTTP call faked (tests never reach Firebase), and the
rule that the service account file must sit outside the repository.
"""

import datetime
import time

import httpx
import pytest

from core.config import REPO_ROOT, Settings, settings
from integrations import push
from integrations.push import PushMessage
from integrations.push import fcm as fcm_module
from integrations.push.fcm import FcmWebChannel
from worker import tasks

MESSAGE = PushMessage(title="T", body="B", link="/stocks/HBL", tag="investiq-1", data={"a": "1"})


@pytest.fixture
def channel(monkeypatch):
    fcm = FcmWebChannel()
    monkeypatch.setattr(fcm, "_access", lambda: ("access-token", "demo-project"))
    return fcm


def _respond(monkeypatch, status, payload=None, calls=None):
    def post(url, json, headers, timeout):
        if calls is not None:
            calls.append((url, json, headers))
        return httpx.Response(status, json=payload or {}, request=httpx.Request("POST", url))

    monkeypatch.setattr("integrations.push.fcm.send_request", post)


def test_a_data_only_message_goes_to_the_v1_endpoint(channel, monkeypatch):
    calls = []
    _respond(monkeypatch, 200, {"name": "projects/demo-project/messages/1"}, calls)
    assert channel.send("device-token", MESSAGE).delivered
    [(url, body, headers)] = calls
    assert url == "https://fcm.googleapis.com/v1/projects/demo-project/messages:send"
    assert headers["Authorization"] == "Bearer access-token"
    message = body["message"]
    assert message["token"] == "device-token"
    assert "notification" not in message  # the service worker draws it
    assert message["data"] == {
        "a": "1",
        "title": "T",
        "body": "B",
        "link": "/stocks/HBL",
        "tag": "investiq-1",
    }
    assert all(isinstance(v, str) for v in message["data"].values())


def test_an_unregistered_token_is_reported_as_dead(channel, monkeypatch):
    payload = {"error": {"status": "NOT_FOUND", "details": [{"errorCode": "UNREGISTERED"}]}}
    _respond(monkeypatch, 404, payload)
    result = channel.send("old-token", MESSAGE)
    assert (result.delivered, result.token_invalid) == (False, True)
    assert result.detail == "http_404:UNREGISTERED"


def test_a_server_error_keeps_the_token(channel, monkeypatch):
    _respond(monkeypatch, 503, {"error": {"status": "UNAVAILABLE"}})
    result = channel.send("token", MESSAGE)
    assert (result.delivered, result.token_invalid, result.detail) == (
        False,
        False,
        "http_503:unknown",
    )


def test_a_network_failure_never_raises(channel, monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectTimeout("slow")

    monkeypatch.setattr("integrations.push.fcm.send_request", fail)
    assert channel.send("token", MESSAGE).detail == "network:ConnectTimeout"


def test_a_sign_in_failure_never_raises_nor_names_the_file(monkeypatch, caplog):
    fcm = FcmWebChannel()
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_FILE", "C:/secret/place/key.json")
    result = fcm.send("token", MESSAGE)
    assert not result.delivered and result.detail.startswith("auth_failed:")
    assert "secret" not in caplog.text


def _settings(path: str) -> Settings:
    return Settings(
        JWT_SECRET="x" * 40,
        JWT_REFRESH_SECRET="y" * 40,
        ENVIRONMENT="development",
        FIREBASE_SERVICE_ACCOUNT_FILE=path,
    )


def test_push_is_off_without_a_file_or_with_a_placeholder():
    assert _settings("").push_unavailable_reason() == "not_configured"
    assert _settings("placeholder_path").push_unavailable_reason() == "not_configured"


def test_a_key_file_inside_the_repository_is_refused():
    inside = REPO_ROOT / "services" / "api" / "firebase-service-account.json"
    assert _settings(str(inside)).push_unavailable_reason() == "file_inside_repository"


def test_a_missing_file_and_a_file_outside_the_repository(tmp_path):
    assert _settings(str(tmp_path / "nope.json")).push_unavailable_reason() == "file_not_found"
    key = tmp_path / "key.json"
    key.write_text("{}")
    assert _settings(str(key)).push_unavailable_reason() is None


# Signing in ahead of the first push (approved 2026-12-05: the cold sign-in took 1.8 s) -------


def _utc_now() -> datetime.datetime:
    return datetime.datetime.now(datetime.UTC).replace(tzinfo=None)


class FakeCredentials:
    """google-auth's service account credentials, without the network."""

    def __init__(self, lifetime=datetime.timedelta(hours=1)):
        self.lifetime = lifetime
        self.fail = False
        self.refreshes = 0
        self.token = None
        self.expiry = None
        self.project_id = "demo-project"

    @property
    def valid(self):
        return self.token is not None and self.expiry > _utc_now()

    def refresh(self, _request):
        if self.fail:
            raise ConnectionError("Google unreachable")
        self.refreshes += 1
        self.token = f"token-{self.refreshes}"
        self.expiry = _utc_now() + self.lifetime


def _until(condition, seconds=3.0):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        time.sleep(0.01)
    return False


@pytest.fixture
def google(monkeypatch):
    credentials = FakeCredentials()
    monkeypatch.setattr(
        "google.oauth2.service_account.Credentials.from_service_account_file",
        lambda *_args, **_kwargs: credentials,
    )
    monkeypatch.setattr(FcmWebChannel, "unavailable_reason", lambda _self: None)
    return credentials


@pytest.fixture
def live_channel(google):
    fcm = FcmWebChannel()
    yield fcm
    fcm.stop_keeping_signed_in()


def test_a_fresh_token_is_reused_and_one_about_to_expire_is_refreshed_first(live_channel, google):
    live_channel._access()
    live_channel._access()
    assert google.refreshes == 1
    google.expiry = _utc_now() + datetime.timedelta(seconds=30)  # under a minute left
    live_channel._access()
    assert google.refreshes == 2


def test_the_worker_start_signs_in_so_the_first_push_does_not(live_channel, google, monkeypatch):
    assert live_channel.keep_signed_in() is True
    assert _until(lambda: google.refreshes == 1)
    _respond(monkeypatch, 200, {"name": "projects/demo-project/messages/1"})
    assert live_channel.send("device-token", MESSAGE).delivered
    assert google.refreshes == 1  # the push used the token the worker already had


def test_the_token_is_refreshed_before_it_expires(live_channel, google, monkeypatch):
    monkeypatch.setattr(fcm_module, "REFRESH_MARGIN", datetime.timedelta(seconds=1))
    monkeypatch.setattr(fcm_module, "SIGN_IN_RETRY_S", 0.05)
    google.lifetime = datetime.timedelta(seconds=1.2)  # refresh due 0.2 s after each sign-in
    live_channel.keep_signed_in()
    assert _until(lambda: google.refreshes >= 3)


def test_a_failed_sign_in_at_start_is_logged_and_the_push_signs_in_itself(
    live_channel, google, monkeypatch, caplog
):
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_FILE", "C:/secret/place/key.json")
    google.fail = True
    with caplog.at_level("WARNING", logger="integrations.push.fcm"):
        assert live_channel.keep_signed_in() is True  # returns at once; nothing blocks
        assert _until(lambda: "FCM sign-in failed (ConnectionError)" in caplog.text)
    assert "secret" not in caplog.text
    google.fail = False
    _respond(monkeypatch, 200, {"name": "projects/demo-project/messages/1"})
    assert live_channel.send("device-token", MESSAGE).delivered
    assert google.refreshes >= 1


def test_nothing_starts_without_firebase_or_twice(google, monkeypatch):
    fcm = FcmWebChannel()
    monkeypatch.setattr(FcmWebChannel, "unavailable_reason", lambda _self: "not_configured")
    assert fcm.keep_signed_in() is False
    monkeypatch.setattr(FcmWebChannel, "unavailable_reason", lambda _self: None)
    try:
        assert fcm.keep_signed_in() is True
        assert fcm.keep_signed_in() is False
    finally:
        fcm.stop_keeping_signed_in()


def test_the_worker_start_hook_never_raises(monkeypatch, caplog):
    class Broken:
        def keep_signed_in(self):
            raise RuntimeError("boom")

    monkeypatch.setitem(push.CHANNELS, "web", Broken())
    with caplog.at_level("WARNING", logger="worker.tasks"):
        tasks.sign_in_push_channels()
    assert "could not start signing in (RuntimeError)" in caplog.text


def test_the_e2e_server_never_uses_a_real_firebase_key(monkeypatch, tmp_path):
    # Found 2026-12-05: with the team's real key in .env, the Playwright API reported push as
    # available and the settings screen lost its "not set up" notice
    from tests.testdb import without_real_push

    key = tmp_path / "key.json"
    key.write_text("{}")
    monkeypatch.setattr(settings, "FIREBASE_SERVICE_ACCOUNT_FILE", str(key))
    assert settings.push_unavailable_reason() is None
    without_real_push()
    assert settings.push_unavailable_reason() == "not_configured"
