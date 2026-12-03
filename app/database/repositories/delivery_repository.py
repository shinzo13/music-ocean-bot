from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.catalog import CatalogResolver
from app.config.log import get_logger
from app.database.models import AudioFile, Batch, Delivery, TrackLink
from app.database.models.download_context import DownloadContext, EntityType
from app.database.models.enums import ServedFrom
from app.modules.musicocean.enums.engine import Engine

logger = get_logger(__name__)


class DeliveryRepository:
    """The download log: who got which track, and which "download all" it came
    from. The catalog resolver fills in what the track is later on."""

    def __init__(self, session: AsyncSession, resolver: Optional[CatalogResolver] = None):
        self.session = session
        self.resolver = resolver

    async def log_delivery(
            self,
            user_id: int,
            provider: Engine,
            external_id: int | str,
            file_id: str,
            file_unique_id: Optional[str],
            served_from: ServedFrom,
            context: DownloadContext,
            entity_type: Optional[EntityType] = None,
            batch_id: Optional[int] = None,
            source_provider: Optional[Engine] = None,
            source_id: Optional[int | str] = None,
            download_speed: Optional[float] = None,
    ) -> None:
        # the log must never cost the user their track
        try:
            audio_file = await self._audio_file(
                file_id, file_unique_id,
                provider=source_provider or provider,
                external_id=source_id if source_provider is not None else external_id,
                download_speed=download_speed
            )
            await self._ensure_link(provider, external_id)
            self.session.add(Delivery(
                user_id=user_id,
                provider=provider,
                external_id=str(external_id),
                audio_file_id=audio_file.id,
                served_from=served_from,
                context=context,
                entity_type=entity_type,
                batch_id=batch_id,
            ))
            await self.session.commit()
        except Exception as e:  # noqa: BLE001
            await self.session.rollback()
            logger.warning(f"could not log delivery of {provider.value} {external_id}: {e!r}")
            return
        if self.resolver is not None:
            self.resolver.resolve_soon(provider, external_id)
            if source_provider is not None:
                self.resolver.resolve_soon(source_provider, source_id)

    async def start_batch(
            self,
            user_id: int,
            provider: Engine,
            entity_type: EntityType,
            external_id: int | str,
            title: Optional[str],
            track_count: int,
    ) -> Batch:
        batch = Batch(
            user_id=user_id,
            provider=provider,
            entity_type=entity_type,
            external_id=str(external_id),
            title=title,
            track_count=track_count,
        )
        self.session.add(batch)
        await self.session.commit()
        return batch

    async def finish_batch(self, batch: Batch, failed_count: int) -> None:
        batch.failed_count = failed_count
        batch.finished_at = datetime.now(timezone.utc)
        await self.session.commit()

    async def _ensure_link(self, provider: Engine, external_id: int | str) -> None:
        await self.session.execute(
            insert(TrackLink)
            .values(provider=provider, external_id=str(external_id))
            .on_conflict_do_nothing()
        )

    async def _audio_file(
            self,
            file_id: str,
            file_unique_id: Optional[str],
            provider: Engine,
            external_id: int | str,
            download_speed: Optional[float],
    ) -> AudioFile:
        # file_id differs between bots and contexts for the same file, the
        # unique id does not; old rows may have only the file_id
        audio_file = (await self.session.execute(
            select(AudioFile).where(or_(
                AudioFile.tg_file_unique_id == file_unique_id,
                AudioFile.tg_file_id == file_id
            )).limit(1)
        )).scalar_one_or_none()
        if audio_file is not None:
            return audio_file

        await self._ensure_link(provider, external_id)
        audio_file = AudioFile(
            tg_file_unique_id=file_unique_id,
            tg_file_id=file_id,
            provider=provider,
            external_id=str(external_id),
            download_speed=download_speed,
        )
        self.session.add(audio_file)
        await self.session.flush()
        return audio_file
