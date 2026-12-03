from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base
from app.database.models.enums import MatchMethod
from app.modules.musicocean.enums.engine import Engine


class TrackLink(Base):
    """A provider's track id. Created as soon as somebody downloads it; the
    catalog track gets filled in later by the resolver."""
    __tablename__ = "track_links"

    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"), primary_key=True)
    external_id: Mapped[str] = mapped_column(String, primary_key=True)
    track_id: Mapped[int | None] = mapped_column(ForeignKey("tracks.id"), index=True, nullable=True)
    match_method: Mapped[MatchMethod | None] = mapped_column(
        Enum(MatchMethod, name="match_method_enum"), nullable=True
    )
    raw_title: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_artist: Mapped[str | None] = mapped_column(String, nullable=True)
    # set once the resolver is done with the link, found or not
    fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # failed lookups; the resolver gives up after a few
    attempts: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")


class AlbumLink(Base):
    __tablename__ = "album_links"

    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"), primary_key=True)
    external_id: Mapped[str] = mapped_column(String, primary_key=True)
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"), index=True)
    match_method: Mapped[MatchMethod] = mapped_column(Enum(MatchMethod, name="match_method_enum"))


class ArtistLink(Base):
    __tablename__ = "artist_links"

    provider: Mapped[Engine] = mapped_column(Enum(Engine, name="engine_enum"), primary_key=True)
    external_id: Mapped[str] = mapped_column(String, primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    match_method: Mapped[MatchMethod] = mapped_column(Enum(MatchMethod, name="match_method_enum"))
