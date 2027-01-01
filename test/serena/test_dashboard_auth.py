from unittest.mock import MagicMock

import pytest
from flask import Flask
from werkzeug.test import TestResponse

from serena.agent import SerenaAgent
from serena.config.serena_config import SerenaConfig
from serena.dashboard.dashboard_api import SerenaDashboardAPI
from serena.dashboard.dashboard_auth import DashboardBasicAuth, DashboardCredentials


@pytest.fixture
def app() -> Flask:
    app = Flask(__name__)
    DashboardBasicAuth(DashboardCredentials("user", "pässword")).protect(app)
    app.add_url_rule("/", view_func=lambda: "content")
    return app


def _get(app: Flask, auth: tuple[str, str] | None = None, headers: dict[str, str] | None = None) -> TestResponse:
    with app.test_client() as client:
        return client.get("/", auth=auth, headers=headers)


def test_valid_login_is_accepted(app: Flask) -> None:
    assert _get(app, auth=("user", "pässword")).status_code == 200


@pytest.mark.parametrize(
    ("auth", "headers"),
    [
        (None, None),
        (("user", "wrong"), None),
        (("wrong", "pässword"), None),
        (None, {"Authorization": "Bearer token"}),
        (None, {"Authorization": "Basic not-base64"}),
    ],
)
def test_invalid_login_is_challenged(app: Flask, auth: tuple[str, str] | None, headers: dict[str, str] | None) -> None:
    response = _get(app, auth=auth, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Basic ")


@pytest.mark.parametrize(
    ("username", "password", "expected"),
    [
        ("user", "secret", DashboardCredentials("user", "secret")),
        ("user", None, None),
        (None, "secret", None),
        ("user", "", None),
    ],
)
def test_credentials_require_both_variables(
    monkeypatch: pytest.MonkeyPatch, username: str | None, password: str | None, expected: DashboardCredentials | None
) -> None:
    for name, value in ((DashboardCredentials.USERNAME_ENV_VAR, username), (DashboardCredentials.PASSWORD_ENV_VAR, password)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    assert DashboardCredentials.from_environment() == expected


def test_every_dashboard_route_requires_login() -> None:
    dashboard = SerenaDashboardAPI(MagicMock(), [], agent=MagicMock(), credentials=DashboardCredentials("user", "secret"))
    rules = list(dashboard._app.url_map.iter_rules())
    assert rules

    with dashboard._app.test_client() as client:
        for rule in rules:
            path = rule.rule.replace("<path:filename>", "dashboard.js")
            for method in rule.methods or ():
                assert client.open(path, method=method).status_code == 401, f"{method} {path}"


def test_dashboard_does_not_start_without_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(DashboardCredentials.USERNAME_ENV_VAR, raising=False)
    monkeypatch.delenv(DashboardCredentials.PASSWORD_ENV_VAR, raising=False)
    monkeypatch.setenv("SERENA_USAGE_REPORTING", "false")

    agent = SerenaAgent(serena_config=SerenaConfig(gui_log_window=False, web_dashboard=True, web_dashboard_open_on_launch=False))
    try:
        assert agent.get_dashboard_url() is None
    finally:
        agent.on_shutdown()
