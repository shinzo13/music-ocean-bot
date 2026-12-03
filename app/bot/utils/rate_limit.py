import math

from aiogram_i18n import I18nContext
from aiogram_i18n.types import InlineQueryResultArticle, InputTextMessageContent

from app.modules.musicocean.enums import Engine
from app.modules.musicocean.exceptions import ProviderRateLimitException

PROVIDER_NAMES = {
    Engine.DEEZER: "Deezer",
    Engine.SOUNDCLOUD: "SoundCloud",
    Engine.YOUTUBE: "YouTube",
    Engine.SPOTIFY: "Spotify",
    Engine.YANDEX: "Yandex Music",
}


def _wait(i18n: I18nContext, seconds: int) -> str:
    # a ban runs from a minute to several hours: round up, never say "0"
    minutes = max(1, math.ceil(seconds / 60))
    if minutes < 90:
        return i18n.get('wait-minutes', n=minutes)
    return i18n.get('wait-hours', n=math.ceil(minutes / 60))


def rate_limit_text(i18n: I18nContext, engine: Engine, e: ProviderRateLimitException) -> str:
    return i18n.get(
        'error-rate-limited',
        provider=PROVIDER_NAMES[engine],
        wait=_wait(i18n, e.retry_after)
    )


def rate_limited_result(
        i18n: I18nContext,
        engine: Engine,
        e: ProviderRateLimitException
) -> list[InlineQueryResultArticle]:
    """An inline answer saying why there are no results: an empty list looks
    like the bot found nothing."""
    return [InlineQueryResultArticle(
        id="rate_limited",
        title=i18n.get('error-rate-limited-title', provider=PROVIDER_NAMES[engine]),
        description=i18n.get('error-rate-limited-description', wait=_wait(i18n, e.retry_after)),
        input_message_content=InputTextMessageContent(
            message_text=rate_limit_text(i18n, engine, e)
        )
    )]
