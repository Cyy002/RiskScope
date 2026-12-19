import json
import pytest
from fastapi.testclient import TestClient
from app import db
from app.api import app

@pytest.fixture
def env(tmp_path,monkeypatch):
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'db.sqlite3')
    monkeypatch.setattr(db,'CREDENTIALS_PATH',tmp_path/'tokens.json')
    with TestClient(app) as client:
        tokens=json.loads((tmp_path/'tokens.json').read_text())
        def h(name): return {'Authorization':'Bearer '+tokens[name]}
        yield client,h

@pytest.fixture
def manager(env):return env[1]('manager')

@pytest.fixture
def engineer(env):return env[1]('engineer')

@pytest.fixture
def outsider(env):return env[1]('outsider')

@pytest.fixture
def c(env):return env[0]

ROOT='/api/projects/demo-chamber'


@pytest.fixture(autouse=True)
def _no_verdict_vote_by_default(monkeypatch):
    """RS_VERDICT_VOTE defaults ON in the shipped config (it was validated that
    way), but it adds a sampled extra model call to every answer. Unit tests
    script call_ollama call-by-call, so they run with the vote off unless a
    test turns it on explicitly (tests/test_verdict_check.py does)."""
    from app import config
    monkeypatch.setattr(config, 'RS_VERDICT_VOTE', False)


@pytest.fixture(autouse=True)
def _advice_note_on_for_unit_tests(monkeypatch):
    # package U-8e: production default is off; the existing advice-verify
    # tests assert the note's content, so unit tests run with it on unless a
    # test switches it off explicitly.
    from app import config
    monkeypatch.setattr(config, 'RS_ADVICE_NOTE', True)
