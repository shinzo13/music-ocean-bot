from aiogram.types import InlineQueryResultArticle

from app.bot.utils.rate_limit import rate_limit_text, rate_limited_result
from app.modules.musicocean.engines.spotify.exceptions import SpotifyRateLimitException
from app.modules.musicocean.enums import Engine
from app.modules.musicocean.exceptions import ProviderRateLimitException


class FakeI18n:
    def get(self, key, **kwargs):
        return f"{key}{kwargs}"


def test_spotify_rate_limit_is_a_provider_rate_limit():
    e = SpotifyRateLimitException(13379)
    assert isinstance(e, ProviderRateLimitException)
    assert e.retry_after == 13379


def test_short_wait_is_said_in_minutes_rounded_up():
    text = rate_limit_text(FakeI18n(), Engine.SPOTIFY, SpotifyRateLimitException(61))
    assert "wait-minutes{'n': 2}" in text
    assert "'provider': 'Spotify'" in text


def test_wait_is_never_zero_minutes():
    text = rate_limit_text(FakeI18n(), Engine.SPOTIFY, SpotifyRateLimitException(0))
    assert "wait-minutes{'n': 1}" in text


def test_long_wait_is_said_in_hours():
    text = rate_limit_text(FakeI18n(), Engine.SPOTIFY, SpotifyRateLimitException(13379))
    assert "wait-hours{'n': 4}" in text


def test_inline_result_explains_the_empty_search():
    results = rate_limited_result(FakeI18n(), Engine.SPOTIFY, SpotifyRateLimitException(120))
    assert len(results) == 1
    assert isinstance(results[0], InlineQueryResultArticle)
    assert results[0].title.startswith("error-rate-limited-title")
