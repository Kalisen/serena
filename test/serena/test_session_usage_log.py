import json
from pathlib import Path

import pytest

from serena.agent import SerenaAgent
from serena.analytics import SessionUsageLog, SessionUsageRecord
from serena.config.serena_config import SerenaConfig
from serena.config.serena_paths import SerenaPaths


def _read_records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_append_creates_the_log_and_keeps_earlier_records(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "usage.jsonl"
    versions = ["1.0.0", "2.0.0"]

    for version in versions:
        SessionUsageLog(str(path)).append(
            SessionUsageRecord(
                started_at="2026-12-31T12:00:00+00:00",
                version=version,
                os="Windows",
                backend="LSP",
                context="claude-code",
                agent_interface="tools",
                dashboard=False,
            )
        )

    assert [record["version"] for record in _read_records(path)] == versions


@pytest.mark.parametrize("disabled", [False, True])
def test_agent_start_is_logged_unless_disabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, disabled: bool) -> None:
    path = tmp_path / "usage.jsonl"
    monkeypatch.setattr(SerenaPaths(), "usage_log_file", str(path))
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("SERENA_USAGE_REPORTING", "false" if disabled else "true")

    agent = SerenaAgent(serena_config=SerenaConfig(gui_log_window=False, web_dashboard=False))
    try:
        if disabled:
            assert not path.exists()
        else:
            (record,) = _read_records(path)
            assert record["version"] == agent.version
            assert record["dashboard"] is False
    finally:
        agent.on_shutdown()
