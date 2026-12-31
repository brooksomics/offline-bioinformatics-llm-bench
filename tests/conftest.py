import subprocess

import pytest

REAL_RUN = subprocess.run


@pytest.fixture(autouse=True)
def never_touch_lm_studio(monkeypatch):
    """A test once unloaded the model in the middle of a real run."""

    def run(cmd, *args, **kwargs):
        assert cmd[0] != "lms", f"test tried to run: {cmd}"
        return REAL_RUN(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)
