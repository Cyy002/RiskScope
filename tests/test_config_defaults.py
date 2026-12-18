"""Package A35 (final/submission-v2-on only): RS_ADVICE_VERIFY/RS_UNIT_REFERENCE/
RS_SINGLE_VERDICT/RS_VERDICT_CHECK must default to on (matching every real-machine
evaluation this build was validated with, see ai_progress/FINAL/U1_SERIES_CANDIDATE.md),
while still being overridable per flag via an explicit env var. Reloads app.config
after mutating os.environ, since the flags are parsed once at import time -- patching
the already-imported module's attribute would not exercise the actual os.getenv()
parsing this test is about.
"""
import importlib

import pytest

from app import config as _config_module

FLAGS = ('RS_ADVICE_VERIFY', 'RS_UNIT_REFERENCE', 'RS_SINGLE_VERDICT', 'RS_VERDICT_CHECK', 'RS_VERDICT_VOTE', 'RS_ARITH_CHECK')


def _reload_with_env(monkeypatch, **env):
    for name in FLAGS:
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return importlib.reload(_config_module)


@pytest.fixture(autouse=True)
def _restore_config_module():
    yield
    importlib.reload(_config_module)  # leave a clean, real-environment module for later tests


@pytest.mark.parametrize('flag', FLAGS)
def test_defaults_to_on_when_unset(monkeypatch, flag):
    c = _reload_with_env(monkeypatch)
    assert getattr(c, flag) is True, flag


@pytest.mark.parametrize('flag', FLAGS)
@pytest.mark.parametrize('off_value', ['0', 'false', 'False', 'no', 'off', 'OFF'])
def test_can_still_be_turned_off_explicitly(monkeypatch, flag, off_value):
    c = _reload_with_env(monkeypatch, **{flag: off_value})
    assert getattr(c, flag) is False, (flag, off_value)
    # the other three must stay on their own (unset) default of True
    for other in FLAGS:
        if other != flag:
            assert getattr(c, other) is True, other


@pytest.mark.parametrize('flag', FLAGS)
@pytest.mark.parametrize('on_value', ['1', 'true', 'yes', 'on'])
def test_explicit_on_values_still_work(monkeypatch, flag, on_value):
    c = _reload_with_env(monkeypatch, **{flag: on_value})
    assert getattr(c, flag) is True, (flag, on_value)
