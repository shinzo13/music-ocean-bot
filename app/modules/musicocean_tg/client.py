import asyncio
import time
from typing import Optional, AsyncGenerator

from aiohttp import ClientError
from aiogram.client.default import DefaultBotProperties
from aiogram.enums.parse_mode import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import BufferedInputFile, URLInputFile, Message

from app.config import log
from app.config.settings import settings
from app.database.repositories import TrackRepository
from app.modules.musicocean.client import MusicOceanClient
from app.modules.musicocean.engines.shared.models import BaseTrackPreview
from app.modules.musicocean.engines.soundcloud.exceptions import SoundCloudSnippetException
from app.modules.musicocean.engines.youtube.exceptions import YoutubeBlockedException
from app.modules.musicocean.enums.engine import Engine
from app.modules.musicocean.utils.id3 import write_mp3_tags
from app.modules.musicocean.utils.id3.write_mp4_tags import replace_mp4_cover
from app.modules.musicocean.utils.square_cover import square_cover
from app.modules.musicocean_tg.models.cached_track import CachedTrack
from app.modules.musicocean_tg.utils import engine_to_prefix
from app.modules.musicocean_tg.worker import TelegramWorker

logger = log.get_logger(__name__)

# what a bot may upload through the telegram api
UPLOAD_LIMIT = 50 * 1024 * 1024


class TrackTooLarge(Exception):
    pass


class TelegramMusicOceanClient(MusicOceanClient):
    pending: dict[int, asyncio.Future[str]] = {}

    def __init__(self, channel_id: int, bot_token: str, workers: Optional[list[str]], watermark: Optional[str]):
        super().__init__(watermark)
        self.channel_id = channel_id
        self.main = TelegramWorker(
            token=bot_token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        self.workers = [
            TelegramWorker(token=t, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
            for t in workers
        ]
        self.pending = {}

    async def checkup(self):
        for executor in self.workers + [self.main]:
            my_id = (await executor.get_me()).id
            try:
                await executor.get_chat(self.channel_id)
            except TelegramBadRequest:
                raise "please send some msg to channel and retry"
            adms = await executor.get_chat_administrators(self.channel_id)
            me = next(u for u in adms if u.user.id == my_id)
            if not me.can_post_messages:
                raise "can't post messages"

    async def _upload_track(
            self,
            engine: Engine,
            track_id: int | str,
            executor: TelegramWorker
    ) -> tuple[Message, Engine | None, int | str | None, float | None]:
        # spotify audio actually comes from deezer (isrc match) or youtube;
        # keep the real source so both ids land in the caption and the db
        source_engine, source_id, cover_override = None, None, None
        if engine == Engine.SPOTIFY:
            source_engine, source_id, cover_override = await self.resolve_spotify_source(track_id)

        logger.debug(f"downloading track {track_id}")
        started = time.monotonic()
        try:
            if source_engine is not None:
                track = await super().download_track(source_engine, source_id)
            else:
                track = await super().download_track(engine, track_id)
        except SoundCloudSnippetException as snippet:
            resolved = await self.resolve_snippet_source(snippet.title, snippet.artist_name)
            if resolved is None:
                raise
            source_engine, source_id = resolved
            logger.info(
                f"soundcloud {track_id} is a 30s snippet, "
                f"downloading from {source_engine.value} {source_id} instead"
            )
            track = await super().download_track(source_engine, source_id)
        except YoutubeBlockedException as blocked:
            # youtube bot checks come and go; the track itself is usually on
            # deezer, and a scrobble the user asked for should not depend on
            # which mood youtube is in
            if not blocked.title or not blocked.artist_name:
                raise
            resolved = await self.resolve_snippet_source(
                blocked.title, blocked.artist_name, exclude=Engine.YOUTUBE
            )
            if resolved is None:
                raise
            source_engine, source_id = resolved
            logger.info(
                f"youtube refused {track_id}, downloading from "
                f"{source_engine.value} {source_id} instead"
            )
            track = await super().download_track(source_engine, source_id)
        elapsed = time.monotonic() - started
        speed = (
            len(track.content) / 1048576 / elapsed
            if track.content and elapsed > 0 else None
        )

        caption = f"<code>{engine_to_prefix(engine)}-{track_id}</code>"
        if source_engine is not None:
            caption = f"<code>{engine_to_prefix(source_engine)}-{source_id}</code>\n{caption}"

        dl_engine = source_engine or engine
        if cover_override:
            try:
                async with self.spotify.session.get(cover_override) as response:
                    response.raise_for_status()
                    cover = await response.read()
                cover = await asyncio.to_thread(square_cover, cover, 1024)
                if dl_engine == Engine.YOUTUBE:
                    track.content = await asyncio.to_thread(replace_mp4_cover, track.content, cover)
                else:
                    track.cover = cover
                    track.content = await asyncio.to_thread(write_mp3_tags, track, track.content)
                track.cover = cover
            except (ClientError, TimeoutError, OSError) as exc:
                logger.warning(f"Spotify cover unavailable for {track_id}: {exc}")

        thumbnail = None
        if track.cover:
            try:
                cover = await asyncio.to_thread(square_cover, track.cover)
                thumbnail = BufferedInputFile(file=cover, filename="cover.jpg")
            except OSError:
                pass
        if thumbnail is None and track.cover_url:
            thumbnail = URLInputFile(track.cover_url)

        if len(track.content) > UPLOAD_LIMIT:
            # checked before the upload rather than after: telegram rejects it
            # anyway, and pushing 50+ MB up just to be told so wastes a worker
            raise TrackTooLarge(
                f"{track.artist_name} - {track.title} is {len(track.content) / 1048576:.0f} MB"
            )

        extension = "m4a" if dl_engine == Engine.YOUTUBE else "mp3"
        logger.debug(f"uploading track {track_id}")
        msg = await executor.send_audio(
            self.channel_id,
            audio=BufferedInputFile(file=track.content, filename=f"{track.artist_name} – {track.title}.{extension}"),
            title=track.title,
            thumbnail=thumbnail,
            performer=track.artist_name,
            duration=track.duration,
            caption=caption
        )
        return msg, source_engine, source_id, speed

    # todo another naming
    async def download_track(
            self,
            engine: Engine,
            track_id: int | str
    ) -> CachedTrack:
        await self.main.wait_and_acquire(timeout=60)
        msg, source_engine, source_id, speed = await self._upload_track(engine, track_id, self.main)
        return CachedTrack(
            track_id=track_id,
            file_id=msg.audio.file_id,
            file_unique_id=msg.audio.file_unique_id,
            artist_name=msg.audio.performer,
            title=msg.audio.title,
            source_engine=source_engine,
            source_id=source_id,
            download_speed=speed
        )

    async def redownload_track(
            self,
            engine: Engine,
            track_id: int | str
    ) -> CachedTrack:
        # like download_track but routed through a worker, not the main bot
        worker = await self._acquire_worker()
        msg, source_engine, source_id, speed = await self._upload_track(engine, track_id, worker)
        return CachedTrack(
            track_id=track_id,
            file_id=msg.audio.file_id,
            file_unique_id=msg.audio.file_unique_id,
            source_engine=source_engine,
            source_id=source_id,
            download_speed=speed
        )

    async def _acquire_worker(self) -> TelegramWorker:
        while True:
            # least-loaded: пробуем наименее загруженных воркеров первыми,
            # чтобы нагрузка размазывалась ровно по всем, а не лилась в первого
            for worker in sorted(self.workers, key=lambda w: w.current_load()):
                if await worker.try_acquire():
                    return worker
            await asyncio.sleep(0.5)

    async def download_tracks(
            self,
            engine: Engine,
            tracks: list[BaseTrackPreview],
            track_repo: TrackRepository
    ) -> AsyncGenerator[CachedTrack | None, None]:

        cached = {
            t.id: await track_repo.get_track(t.id, engine)
            for t in tracks
        }

        # todo
        async def download_one(track_id: int | str) -> CachedTrack:
            if cached[track_id]:
                return CachedTrack(
                    track_id=track_id,
                    file_id=cached[track_id].telegram_file_id,  # noqa
                    file_unique_id=cached[track_id].telegram_file_unique_id,  # noqa
                    from_cache=True
                )
            worker = await self._acquire_worker()
            msg, source_engine, source_id, speed = await self._upload_track(engine, track_id, worker)

            return CachedTrack(
                track_id=track_id,
                file_id=msg.audio.file_id,
                file_unique_id=msg.audio.file_unique_id,
                source_engine=source_engine,
                source_id=source_id,
                download_speed=speed
            )

        # every track is held in memory while it uploads, so only a few may be
        # in flight at once no matter how big the album is
        slots = asyncio.Semaphore(settings.limits.batch_concurrency)

        async def download_one_indexed(index: int, track_id: int | str):
            # a single dead track (404, geoblock, snippet-only) must not abort
            # the whole batch — report it as None and let the caller count it
            async with slots:
                try:
                    return index, await download_one(track_id)
                except Exception as e:  # noqa: BLE001
                    logger.warning(f"failed to download track {track_id} in batch: {e!r}")
                    return index, None

        futures = [download_one_indexed(i, t.id) for i, t in enumerate(tracks)]
        pending_results = {}
        next_yield = 0

        for coro in asyncio.as_completed(futures):
            idx, result = await coro
            pending_results[idx] = result
            while next_yield in pending_results:
                yield pending_results.pop(next_yield)
                next_yield += 1