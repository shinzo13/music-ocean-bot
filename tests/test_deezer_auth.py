import asyncio

import pytest

from app.modules.musicocean.engines.deezer import client as deezer_client
from app.modules.musicocean.engines.deezer.client import DeezerClient


class FakeDeezer:
    """Stands in for deezer: knows which arls are alive and counts logins."""

    def __init__(self, alive: set[str], login_gives: str | None):
        self.alive = alive
        self.login_gives = login_gives
        self.logins = 0


@pytest.fixture
def make_client(monkeypatch):
    def make(alive=(), login_gives=None, saved=()):
        deezer = FakeDeezer(set(alive), login_gives)
        events = {"renewed": [], "lost": 0}

        async def get_arl(email, password):
            deezer.logins += 1
            if deezer.login_gives is None:
                raise ValueError("refused")
            return deezer.login_gives

        async def renewed(arl):
            events["renewed"].append(arl)

        async def lost():
            events["lost"] += 1

        monkeypatch.setattr(deezer_client, "get_arl", get_arl)
        monkeypatch.setattr(deezer_client, "ClientSession", lambda **_: None)
        c = DeezerClient("mail", "pass", saved_arls=list(saved), on_arl_renewed=renewed, on_auth_lost=lost)

        async def load_user():
            return c.arl in deezer.alive

        c._load_user = load_user
        c._use_arl = lambda arl: setattr(c, "arl", arl)

        return c, deezer, events

    return make


def test_saved_arl_is_used_without_logging_in(make_client):
    c, deezer, events = make_client(alive={"old"}, login_gives="new", saved=["old"])
    asyncio.run(c.setup())
    assert c.arl == "old"
    assert deezer.logins == 0


def test_falls_back_to_the_next_saved_arl_before_logging_in(make_client):
    c, deezer, events = make_client(alive={"env"}, login_gives="new", saved=["db", "env"])
    asyncio.run(c.setup())
    assert c.arl == "env"
    assert deezer.logins == 0


def test_dead_arl_is_renewed_by_logging_in(make_client):
    c, deezer, events = make_client(alive={"new"}, login_gives="new", saved=["old"])
    asyncio.run(c.setup())
    assert c.arl == "new"
    assert deezer.logins == 1
    assert events == {"renewed": ["new"], "lost": 0}


def test_failed_login_is_reported_once(make_client):
    c, deezer, events = make_client(alive=set(), login_gives=None, saved=["old"])
    asyncio.run(c.setup())
    asyncio.run(c._refresh_license_token())
    assert c.auth_lost
    assert events["lost"] == 1


def test_login_is_not_retried_within_the_cooldown(make_client):
    c, deezer, events = make_client(alive=set(), login_gives=None, saved=["old"])
    asyncio.run(c.setup())
    for _ in range(5):
        asyncio.run(c._refresh_license_token())
    assert deezer.logins == 1


def test_login_is_retried_after_the_cooldown(make_client):
    c, deezer, events = make_client(alive=set(), login_gives=None, saved=["old"])
    asyncio.run(c.setup())
    c._last_login -= DeezerClient.LOGIN_COOLDOWN + 1
    deezer.login_gives = "new"
    deezer.alive.add("new")
    asyncio.run(c._refresh_license_token())
    assert c.arl == "new"
    assert not c.auth_lost
    assert deezer.logins == 2


def test_failing_callbacks_do_not_break_the_client(make_client):
    c, deezer, events = make_client(alive={"new"}, login_gives="new", saved=["old"])

    async def broken(*_):
        raise RuntimeError("telegram is down")

    c.on_arl_renewed = broken
    asyncio.run(c.setup())
    assert c.arl == "new"
