"""Regression test for the deploy_skills sandbox-user chown gap.

Pins the fix for the user-visible bug where claude-agent-acp under the
default `--sandbox-user agent` died on every shell invocation with
``EACCES: permission denied, mkdir '/home/agent/.claude/session-env'``.

Root cause: deploy_skills runs as root and `mkdir -p` creates skill_path
parents (e.g. `/home/agent/.claude/skills`) leaving the parent dir
(`/home/agent/.claude/`) owned by root. The agent user later cannot
write peer files into its own home dir at runtime.

Must fail on ``main`` (no chown emitted) and pass after the fix.
"""

from __future__ import annotations

import asyncio
from pathlib import Path


def test_deploy_skills_chowns_sandbox_user_home() -> None:
    """When sandbox_user is set, deploy_skills must chown the skill path
    parents back to the sandbox user after the root-owned mkdir."""
    from benchflow._agent_setup import deploy_skills
    from benchflow.agents.registry import AgentConfig

    captured_cmds: list[str] = []

    class FakeEnv:
        async def exec(self, cmd: str, **kwargs):
            captured_cmds.append(cmd)
            return type("R", (), {"stdout": "", "stderr": "", "returncode": 0})()

        async def upload_dir(self, *args, **kwargs):
            pass

    class FakeTaskConfig:
        class environment:
            skills_dir = "/root/skills"

    class FakeTask:
        config = FakeTaskConfig()

    # Mimic claude-agent-acp's $HOME-based skill_paths
    cfg = AgentConfig(
        name="claude-agent-acp",
        description="test",
        skill_paths=["$HOME/.claude/skills"],
        install_cmd="true",
        launch_cmd="true",
        protocol="acp",
    )

    asyncio.run(deploy_skills(
        env=FakeEnv(),
        task_path=Path("/tmp/nonexistent-task"),
        skills_dir=None,  # use task.config.environment.skills_dir
        agent_cfg=cfg,
        sandbox_user="agent",
        agent_cwd="/app",
        task=FakeTask(),
    ))

    # The exec'd command must include a chown back to the sandbox user.
    # Without it, /home/agent/.claude/ stays root-owned and the agent
    # gets EACCES at runtime.
    distribution_cmd = next(
        (c for c in captured_cmds if "mkdir" in c and "/home/agent" in c),
        None,
    )
    assert distribution_cmd is not None, (
        f"Expected a distribution command targeting /home/agent. "
        f"Captured: {captured_cmds}"
    )
    assert "chown -R agent:agent /home/agent" in distribution_cmd, (
        f"deploy_skills must chown the sandbox-user home back to the "
        f"sandbox user after the root-owned mkdir. Got: {distribution_cmd}"
    )
