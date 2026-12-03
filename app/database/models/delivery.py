from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, Enum, Float, ForeignKey, ForeignKeyConstraint, Index, \
    Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base
from app.database.models.download_context import DownloadContext, EntityType
from app.database.models.enums import ServedFrom
from app.modules.musicocean.enums.engine import Engine


class Batch(Base):
    """One "download all" of an album or a playlist."""
    __tablename__ = "batches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"), index=True)
    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"))
    entity_type: Mapped[EntityType] = mapped_column(Enum(EntityType, name="entity_type_enum"))
    # null for batches guessed from old downloads where the id was never saved
    external_id: Mapped[str | None] = mapped_column(String, nullable=True)
    album_id: Mapped[int | None] = mapped_column(ForeignKey("albums.id"), nullable=True)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    track_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failed_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # guessed from deliveries made before batches were recorded
    inferred: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AudioFile(Base):
    """A file uploaded to telegram."""
    __tablename__ = "audio_files"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    # a few old uploads never had it saved
    tg_file_unique_id: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    tg_file_id: Mapped[str] = mapped_column(String)
    # where the audio really came from: deezer for most spotify requests
    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"))
    external_id: Mapped[str] = mapped_column(String)
    # MB/s of the audio fetch
    download_speed: Mapped[float | None] = mapped_column(Float, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["provider", "external_id"],
            ["track_links.provider", "track_links.external_id"]
        ),
        Index("ix_audio_files_provider_external_id", "provider", "external_id"),
    )


class Delivery(Base):
    """One track handed to a user, cache hits included."""
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    # what the user asked for
    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"))
    external_id: Mapped[str] = mapped_column(String)
    audio_file_id: Mapped[int | None] = mapped_column(ForeignKey("audio_files.id"), nullable=True)
    # null for deliveries carried over from base_tracks
    served_from: Mapped[ServedFrom | None] = mapped_column(
        Enum(ServedFrom, name="served_from_enum"), nullable=True
    )
    context: Mapped[DownloadContext] = mapped_column(Enum(DownloadContext, name="download_context_enum"))
    # set for a single track picked from an entity too, not only for batches
    entity_type: Mapped[EntityType | None] = mapped_column(
        Enum(EntityType, name="entity_type_enum"), nullable=True
    )
    batch_id: Mapped[int | None] = mapped_column(ForeignKey("batches.id"), index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["provider", "external_id"],
            ["track_links.provider", "track_links.external_id"]
        ),
        Index("ix_deliveries_user_id_created_at", "user_id", "created_at"),
        Index("ix_deliveries_provider_external_id", "provider", "external_id"),
    )
