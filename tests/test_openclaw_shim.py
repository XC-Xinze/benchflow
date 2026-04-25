"""Regression tests for the openclaw ACP shim's gcloud ADC bootstrap.

Pins the fix for the user-visible bug where `bench run -a openclaw -m
anthropic-vertex/...` died on first launch because
`openclaw plugins enable google` exceeded the hard-coded 10s timeout
in `setup_gcloud_adc()` and the unhandled `TimeoutExpired` killed the
ACP shim's main loop.

Must fail on `main` (TimeoutExpired propagates) and pass after the fix.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from benchflow.agents.openclaw_acp_shim import setup_gcloud_adc


def test_setup_gcloud_adc_tolerates_plugin_timeout(
    tmp_path: Path, monkeypatch
) -> None:
    """A timeout from `openclaw plugins enable google` must not raise.

    The plugin enable is idempotent — even if it times out on a slow
    first install, the next session sees it already enabled. Letting
    the exception propagate kills the entire ACP session and gives the
    user a misleading "Authentication required" failure.
    """
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setenv("HOME", str(fake_home))
    monkeypatch.setattr(Path, "home", lambda: fake_home)
    monkeypatch.setenv(
        "GOOGLE_APPLICATION_CREDENTIALS_JSON",
        json.dumps({"type": "authorized_user", "refresh_token": "fake"}),
    )

    def boom(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd=args[0], timeout=10)

    monkeypatch.setattr(subprocess, "run", boom)

    setup_gcloud_adc()  # must not raise

    adc_path = fake_home / ".config" / "gcloud" / "application_default_credentials.json"
    assert adc_path.exists(), "ADC file should still be written even if plugin enable times out"
