"""gh() retries a transient GitHub 5xx and fails at once on anything else (issue #252).

A fake `gh` first on PATH fails the first FAIL_TIMES calls with FAIL_MSG, then prints "ok".
It logs every call, so the test counts the attempts. time.sleep is patched: no test waits.
"""
import importlib.util
import os
import stat
from pathlib import Path

import pytest

FAKE = """#!/bin/sh
echo call >> "$GH_LOG"
n=$(wc -l < "$GH_LOG")
if [ "$n" -le "$FAIL_TIMES" ]; then echo "$FAIL_MSG" >&2; exit 1; fi
echo ok
"""
HTTP_503 = "gh: No server is currently available to service your request. (HTTP 503)"


@pytest.fixture
def world(tmp_path, monkeypatch):
    gh = tmp_path / "gh"
    gh.write_text(FAKE)
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls.log"
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GH_LOG", str(log))
    spec = importlib.util.spec_from_file_location("babysit_gh_retry", Path(__file__).with_name("babysit.py"))
    babysit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(babysit)
    sleeps = []
    monkeypatch.setattr(babysit.time, "sleep", sleeps.append)

    def run(fail_times, msg):
        monkeypatch.setenv("FAIL_TIMES", str(fail_times))
        monkeypatch.setenv("FAIL_MSG", msg)
        try:
            return babysit.gh("api", "user")
        finally:
            run.calls = len(log.read_text().splitlines()) if log.exists() else 0
    run.sleeps = sleeps
    return run


@pytest.mark.parametrize("msg", [HTTP_503, "gh: Bad Gateway (HTTP 502)", "gh: Gateway Timeout (HTTP 504)"])
def test_a_transient_5xx_is_retried_and_the_call_succeeds(world, msg):
    assert world(1, msg) == "ok\n"
    assert world.calls == 2
    assert len(world.sleeps) == 1


def test_a_5xx_that_persists_fails_after_a_few_attempts(world, capsys):
    with pytest.raises(SystemExit):
        world(99, HTTP_503)
    assert world.calls == 4
    assert "HTTP 503" in capsys.readouterr().err


@pytest.mark.parametrize("msg", ["gh: Not Found (HTTP 404)", "HTTP 422: already_exists",
                                 "gh: Bad credentials (HTTP 401)", "unknown flag: --nope"])
def test_any_other_error_fails_at_once_without_retry(world, msg, capsys):
    with pytest.raises(SystemExit):
        world(1, msg)
    assert world.calls == 1
    assert world.sleeps == []
    assert msg in capsys.readouterr().err
