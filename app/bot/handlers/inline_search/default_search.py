import re

from aiogram import Router, F
from aiogram.types import InlineQuery
from aiogram_i18n import I18nContext
from dishka import FromDishka

from app.bot.utils.rate_limit import rate_limited_result
from app.bot.utils.search_results import get_track_results, usage_guide_result
from app.config.log import get_logger
from app.database.models import User as DatabaseUser  # TODO costyl
from app.modules.musicocean.exceptions import ProviderException, ProviderRateLimitException
from app.modules.musicocean_tg import TelegramMusicOceanClient
from app.modules.musicocean_tg.utils import prefix_to_engine

logger = get_logger(__name__)

router = Router()


@router.inline_query(F.query.regexp(r'^(?:(dz|sc|yt|sp):)?(.+)$').as_('match'))
async def inline_query(
        query: InlineQuery,
        match: re.Match,
        user: DatabaseUser,
        i18n: I18nContext,
        musicocean: FromDishka[TelegramMusicOceanClient],
):
    logger.info(f"User #{query.from_user.id} searched for \"{query.query}\"")

    engine_prefix, search_query = match.groups()

    if not engine_prefix:
        engine = user.settings.selected_engine
    else:
        try:
            engine = prefix_to_engine(engine_prefix)
        except ValueError:
            await query.answer(usage_guide_result())
            return

    logger.debug(f"Engine: {engine}, search query: \"{search_query}\"")
    try:
        matches = await musicocean.search_tracks(engine, search_query)
    except ProviderRateLimitException as e:
        logger.warning(f"search rate limited on {engine} for {search_query!r}: {e!r}")
        await query.answer(rate_limited_result(i18n, engine, e), cache_time=0, is_personal=True)
        return
    except ProviderException as e:
        # a rejected query or a flaky engine shouldn't blow up the inline session
        logger.warning(f"search failed on {engine} for {search_query!r}: {e!r}")
        await query.answer([], cache_time=0, is_personal=True)
        return
    res = await get_track_results(engine, matches, user.settings.track_preview_covers)
    logger.debug(f"Got {len(res)} results")
    await query.answer(res, cache_time=0, is_personal=True)
