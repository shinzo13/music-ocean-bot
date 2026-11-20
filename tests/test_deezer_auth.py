import asyncio

from app.modules.musicocean.engines.deezer.client import DeezerClient


def _client(reports: list):
    async def on_auth_lost():
        reports.append(1)
    return DeezerClient("", "", on_auth_lost=on_auth_lost)


def test_guest_session_is_reported_once():
    reports = []
    client = _client(reports)
    asyncio.run(client._check_auth(0))
    asyncio.run(client._check_auth(0))
    assert client.auth_lost
    assert reports == [1]


def test_logged_in_session_is_not_reported():
    reports = []
    client = _client(reports)
    asyncio.run(client._check_auth(6767332063))
    assert not client.auth_lost
    assert reports == []


def test_recovered_session_is_reported_again_when_lost():
    reports = []
    client = _client(reports)
    asyncio.run(client._check_auth(0))
    asyncio.run(client._check_auth(42))
    asyncio.run(client._check_auth(0))
    assert reports == [1, 1]


def test_failing_report_does_not_break_the_client():
    async def on_auth_lost():
        raise RuntimeError("telegram is down")
    client = DeezerClient("", "", on_auth_lost=on_auth_lost)
    asyncio.run(client._check_auth(0))
    assert client.auth_lost
