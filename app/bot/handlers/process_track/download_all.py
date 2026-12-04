import asyncio
import re

from aiogram import Router, F
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.filters import CommandStart
from aiogram.types import Chat, Message, User
from aiogram_i18n import I18nContext
from dishka import FromDishka

from app.bot.utils.admin_notify import notify_admins_group
from app.bot.utils.batch_guard import BatchBusy, UserBatchBusy, batch_guard
from app.bot.utils.get_engine_emoji import get_engine_emoji
from app.bot.utils.rate_limit import rate_limit_text
from app.bot.utils.save_track import save_track_with_source
from app.config.settings import settings
from app.database.models.download_context import DownloadContext, EntityType, DownloadMode
from app.database.models.enums import ServedFrom
from app.database.repositories import DeliveryRepository, TrackRepository, UserRepository
from app.modules.musicocean.enums import Engine
from app.modules.musicocean.exceptions import ProviderRateLimitException
from app.modules.musicocean_tg import TelegramMusicOceanClient
from app.modules.musicocean_tg.utils import prefix_to_engine

from app.config.log import get_logger

logger = get_logger(__name__)

router = Router()


async def answer_audio_retrying(message: Message, file_id: str, attempts: int = 3):
    for attempt in range(attempts):
        try:
            return await message.answer_audio(audio=file_id)
        except TelegramNetworkError:
            if attempt == attempts - 1:
                raise
            await asyncio.sleep(3 * (attempt + 1))


@router.message(
    CommandStart(
        deep_link=True,
        magic=F.args.regexp(r'^(dz|sc|yt|sp)_(al|pl|ar)_([\w-]+)$').as_("deeplink_match")
    )
)
async def handle_deeplink(
        message: Message,
        deeplink_match: re.Match,
        musicocean: FromDishka[TelegramMusicOceanClient],
        track_repo: FromDishka[TrackRepository],
        user_repo: FromDishka[UserRepository],
        delivery_repo: FromDishka[DeliveryRepository],
        i18n: I18nContext,
):
    # anonymous senders (posting as a channel) have no from_user; use the
    # sender channel as a fallback so downloads still attribute to someone
    sender = message.from_user or message.sender_chat

    engine_prefix = deeplink_match.group(1)
    entity_type = deeplink_match.group(2)
    entity_id = deeplink_match.group(3)

    try:
        engine = prefix_to_engine(engine_prefix)
    except ValueError:
        await message.answer(i18n.get('invalid-link') + "\n\n" + i18n.get('support-hint'))
        return

    try:
        async with batch_guard.reserve(sender.id):
            await download_entity(
                message=message,
                engine=engine,
                entity_type=entity_type,
                entity_id=entity_id,
                sender=sender,
                musicocean=musicocean,
                track_repo=track_repo,
                user_repo=user_repo,
                delivery_repo=delivery_repo,
                i18n=i18n,
            )
    except ProviderRateLimitException as e:
        await message.answer(rate_limit_text(i18n, engine, e))
    except UserBatchBusy:
        await message.answer(i18n.get('batch-already-running'))
    except BatchBusy:
        await message.answer(i18n.get('bot-busy'))


async def download_entity(
        message: Message,
        engine: Engine,
        entity_type: str,
        entity_id: str,
        sender: User | Chat,
        musicocean: TelegramMusicOceanClient,
        track_repo: TrackRepository,
        user_repo: UserRepository,
        delivery_repo: DeliveryRepository,
        i18n: I18nContext,
):
    if engine in (Engine.DEEZER, Engine.SOUNDCLOUD):
        entity_id = int(entity_id)

    engine_emoji = get_engine_emoji(engine)

    entity_kind = EntityType.ALBUM if entity_type == "al" else EntityType.PLAYLIST

    match entity_type:
        case "al":
            group_tracks = True  # todo!! maybe..
            album = await musicocean.get_album(engine, entity_id)
            tracks = await musicocean.get_album_tracks(engine, entity_id)
            group_artist, group_title = album.artist_name, album.title
            text = i18n.get(
                'entity-album',
                title=album.title,
                artist_name=album.artist_name,
                cover_url=album.cover_url
            )
        case "pl":
            group_tracks = False
            playlist = await musicocean.get_playlist(engine, entity_id)
            tracks = await musicocean.get_playlist_tracks(engine, entity_id)
            group_artist, group_title = "", playlist.title
            text = i18n.get(
                'entity-playlist',
                title=playlist.title,
                track_count=playlist.track_count,
                cover_url=playlist.cover_url
            )
        # here was artist but nah i wont download all the artists tracks
        case _:
            await message.answer(i18n.get('invalid-link') + "\n\n" + i18n.get('support-hint'))
            return

    await message.answer(text)

    limit = settings.limits.max_entity_tracks
    if len(tracks) > limit:
        tracks = tracks[:limit]
        await message.answer(i18n.get('entity-truncated', limit=limit))

    await message.answer(i18n.get('downloading'))

    # notify admins once about the group, not about each track
    notify_admins = await user_repo.get_notify_admin_ids(settings.telegram.admins)
    id_label = "Album ID" if entity_kind == EntityType.ALBUM else "Playlist ID"
    await notify_admins_group(
        message.bot, notify_admins,
        engine, group_artist, group_title,
        entity_id, sender, id_label
    )

    batch = await delivery_repo.start_batch(
        user_id=sender.id,
        provider=engine,
        entity_type=entity_kind,
        external_id=entity_id,
        title=group_title,
        track_count=len(tracks),
    )

    failed = 0
    async for track in musicocean.download_tracks(
            engine,
            tracks,
            track_repo
    ):
        if track is None:
            failed += 1
            continue
        # one bad track (stale file_id, network hiccup) must not kill the batch
        try:
            served_from = ServedFrom.CACHE if track.from_cache else ServedFrom.FRESH
            try:
                sent = await answer_audio_retrying(message, track.file_id)
            except TelegramBadRequest:
                # cached file_id went stale (e.g. legacy worker upload) — re-fetch
                # fresh through a worker (not the main bot) and refresh the cached row
                fresh = await musicocean.redownload_track(engine, track.track_id)
                track, served_from = fresh, ServedFrom.FRESH
                sent = await answer_audio_retrying(message, fresh.file_id)
                await track_repo.update_file(
                    track.track_id, engine,
                    sent.audio.file_id, sent.audio.file_unique_id
                )

            # todo move db-saving logic to one place (handlers or tg_musicocean)
            await save_track_with_source(
                track_repo,
                engine=engine,
                track_id=track.track_id,
                cached=track,
                file_id=sent.audio.file_id,
                file_unique_id=sent.audio.file_unique_id,
                user_id=sender.id,
                download_context=DownloadContext.ENTITY,
                entity_type=entity_kind,
                download_mode=DownloadMode.MULTI
            )
            await delivery_repo.log_delivery(
                user_id=sender.id,
                provider=engine,
                external_id=track.track_id,
                file_id=sent.audio.file_id,
                file_unique_id=sent.audio.file_unique_id,
                served_from=served_from,
                context=DownloadContext.ENTITY,
                entity_type=entity_kind,
                batch_id=batch.id,
                source_provider=track.source_engine,
                source_id=track.source_id,
                download_speed=track.download_speed,
            )
        except Exception as e:
            failed += 1
            logger.warning(f"skipping track {track.track_id} in batch: {e}")

    await delivery_repo.finish_batch(batch, failed)

    done_text = i18n.get('downloaded')
    if failed:
        done_text += f" ({failed} failed)"
    await message.answer(done_text)
