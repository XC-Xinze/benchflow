"""Regression tests for `bench eval create --agent-env / --ae`.

Pins the fix for the gap discovered while testing Vertex AI runs:
`bench run` accepted `--ae KEY=VALUE` but `bench eval create` did not,
so users with no Anthropic API key (Vertex-only) could not thread
provider-specific env vars through `eval create`.

Both tests must fail on `main` before the fix and pass after:
- `test_agent_env_flag_in_help` — typer rejects unknown `--agent-env`
  before the fix, so `--help` text won't contain it.
- `test_agent_env_threaded_into_trial_config` — without the parsing
  block + TrialConfig wiring, the env dict never reaches the trial.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, patch

from typer.testing import CliRunner


def _make_task(tmp_path: Path) -> Path:
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text('schema_version = "1.1"\n')
    (task / "instruction.md").write_text("solve\n")
    return task


def test_agent_env_flag_in_help() -> None:
    """`bench eval create --help` lists --agent-env / --ae."""
    from benchflow.cli.main import app

    result = CliRunner().invoke(app, ["eval", "create", "--help"])
    assert result.exit_code == 0
    assert "--agent-env" in result.stdout
    assert "--ae" in result.stdout


def test_agent_env_threaded_into_trial_config(
    tmp_path: Path, monkeypatch
) -> None:
    """`--ae KEY=VALUE` lands in TrialConfig.agent_env for the single-task path."""
    from benchflow.cli.main import eval_create
    from benchflow.models import RunResult

    task = _make_task(tmp_path)
    captured: dict = {}

    async def fake_create(config):
        captured["config"] = config
        trial = type("FakeTrial", (), {})()
        trial.run = AsyncMock(
            return_value=RunResult(
                task_name="task",
                agent_name="oracle",
                rewards={"reward": 1.0},
                n_tool_calls=0,
            )
        )
        return trial

    try:
        with patch("benchflow.trial.Trial.create", new=fake_create):
            eval_create(
                config_file=None,
                tasks_dir=task,
                agent="oracle",
                model=None,
                environment="docker",
                concurrency=1,
                jobs_dir=str(tmp_path / "jobs"),
                sandbox_user="agent",
                skills_dir=None,
                agent_env=["FOO=bar", "BAZ=qux"],
            )
    finally:
        # eval_create runs asyncio.run() internally — restore a fresh loop
        # so subsequent tests using deprecated get_event_loop() don't break.
        # Mirrors the cleanup in test_oracle_chokepoint.py.
        asyncio.set_event_loop(asyncio.new_event_loop())

    cfg = captured["config"]
    assert cfg.agent_env == {"FOO": "bar", "BAZ": "qux"}
