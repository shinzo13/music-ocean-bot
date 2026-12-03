from datetime import date

from sqlalchemy import BigInteger, Boolean, Date, Enum, ForeignKey, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base
from app.database.models.enums import AlbumKind, ArtistRole


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String)
    image_url: Mapped[str | None] = mapped_column(String, nullable=True)


class Album(Base):
    __tablename__ = "albums"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    title: Mapped[str] = mapped_column(String)
    upc: Mapped[str | None] = mapped_column(String, unique=True, nullable=True)
    kind: Mapped[AlbumKind | None] = mapped_column(Enum(AlbumKind, name="album_kind_enum"), nullable=True)
    release_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    # how many tracks the release has, to tell a whole album from a few picks
    track_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cover_url: Mapped[str | None] = mapped_column(String, nullable=True)


class Track(Base):
    """A track as it sits on one release: the same recording on a single and on
    the album is two rows sharing an isrc, so group by isrc to count a song."""
    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    title: Mapped[str] = mapped_column(String)
    isrc: Mapped[str | None] = mapped_column(String(12), index=True, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    explicit: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    album_id: Mapped[int | None] = mapped_column(ForeignKey("albums.id"), index=True, nullable=True)
    disc_no: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    track_no: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)


class TrackArtist(Base):
    __tablename__ = "track_artists"

    track_id: Mapped[int] = mapped_column(ForeignKey("tracks.id"), primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), primary_key=True, index=True)
    role: Mapped[ArtistRole] = mapped_column(
        Enum(ArtistRole, name="artist_role_enum"),
        default=ArtistRole.MAIN,
        server_default=ArtistRole.MAIN.value
    )
    position: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")


class AlbumArtist(Base):
    __tablename__ = "album_artists"

    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"), primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), primary_key=True, index=True)
    position: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")


class Genre(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True)


class AlbumGenre(Base):
    __tablename__ = "album_genres"

    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"), primary_key=True)
    genre_id: Mapped[int] = mapped_column(ForeignKey("genres.id"), primary_key=True)
