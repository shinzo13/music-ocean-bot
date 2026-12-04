import asyncio
import time
from datetime import date, datetime, timezone
from typing import Optional

from aiohttp import ClientSession
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.catalog.batches import infer_batches
from app.catalog.deezer_api import DeezerPublicAPI
from app.config.log import get_logger
from app.database.models import Album, AlbumArtist, AlbumGenre, AlbumLink, Artist, ArtistLink, Genre, Track, \
    TrackArtist, TrackLink
from app.database.models.enums import AlbumKind, ArtistRole, MatchMethod
from app.modules.musicocean.engines.soundcloud import SoundCloudClient
from app.modules.musicocean.engines.soundcloud.exceptions import SoundCloudDataException
from app.modules.musicocean.engines.spotify.client import SpotifyClient
from app.modules.musicocean.engines.spotify.exceptions import SpotifyDataException, SpotifyRateLimitException
from app.modules.musicocean.enums.engine import Engine
from app.modules.musicocean.utils.title_match import artists_match, name_candidates, normalize_title, titles_match

logger = get_logger(__name__)

# a link that failed this many times is left alone
MAX_ATTEMPTS = 3
# how often the bot looks for new links
IDLE_INTERVAL = 300
# the bot searches spotify with the same key: an unthrottled backfill got it
# banned for hours once
SPOTIFY_INTERVAL = 3.0

DEEZER_KINDS = {
    "album": AlbumKind.ALBUM,
    "ep": AlbumKind.EP,
    "single": AlbumKind.SINGLE,
    "compile": AlbumKind.COMPILATION,
}
SPOTIFY_KINDS = {
    "album": AlbumKind.ALBUM,
    "single": AlbumKind.SINGLE,
    "compilation": AlbumKind.COMPILATION,
}


def _parse_date(value: Optional[str]) -> Optional[date]:
    # deezer says 0000-00-00 for unknown, spotify may give only a year or a month
    if not value:
        return None
    parts = value.split("-") + ["01", "01"]
    try:
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


class CatalogResolver:
    """Turns provider ids people downloaded into tracks, albums and artists.

    Deezer is the catalog of record: whatever can be matched to a deezer track
    is built from deezer's data, so a song asked for on spotify and on deezer
    ends up as the same row."""

    def __init__(
            self,
            session_factory: async_sessionmaker[AsyncSession],
            spotify: Optional[SpotifyClient] = None,
            soundcloud: Optional[SoundCloudClient] = None,
    ):
        self.session_factory = session_factory
        self.spotify = spotify
        self.soundcloud = soundcloud
        self.deezer = DeezerPublicAPI()
        self.http: Optional[ClientSession] = None

        self._task: Optional[asyncio.Task] = None
        self._soon: set[asyncio.Task] = set()
        # one link at a time: two passes creating the same album at once would
        # trip over its unique upc
        self._lock = asyncio.Lock()
        self._spotify_lock = asyncio.Lock()
        self._spotify_last = 0.0
        self._spotify_paused_until = 0.0

    # background loop

    def start(self):
        self._task = asyncio.create_task(self._run())

    async def _run(self):
        while True:
            try:
                await self.resolve_pending()
            except Exception as e:  # noqa: BLE001 — the loop must outlive one bad pass
                logger.exception(f"catalog pass failed: {e!r}")
            await asyncio.sleep(IDLE_INTERVAL)

    def resolve_soon(self, provider: Engine, external_id: int | str):
        """Fills in a link right after its track went out; the loop picks up
        whatever fails here."""
        task = asyncio.create_task(self._resolve_one(provider, str(external_id)))
        # the loop keeps only weak references to tasks
        self._soon.add(task)
        task.add_done_callback(self._soon.discard)

    async def close(self):
        if self._task:
            self._task.cancel()
        await self.deezer.close()
        if self.http:
            await self.http.close()

    # resolving

    async def resolve_pending(self) -> int:
        async with self.session_factory() as session:
            pending = (await session.execute(
                select(TrackLink.provider, TrackLink.external_id)
                .where(TrackLink.fetched_at.is_(None), TrackLink.attempts < MAX_ATTEMPTS)
            )).all()
        if pending:
            logger.info(f"resolving {len(pending)} track links")
        for i, (provider, external_id) in enumerate(pending, 1):
            await self._resolve_one(provider, external_id)
            if i % 100 == 0:
                logger.info(f"resolved {i}/{len(pending)} track links")

        async with self.session_factory() as session:
            await infer_batches(session)
            await session.commit()
        return len(pending)

    async def _resolve_one(self, provider: Engine, external_id: str):
        async with self._lock:
            await self._resolve_one_locked(provider, external_id)

    async def _resolve_one_locked(self, provider: Engine, external_id: str):
        if provider == Engine.SPOTIFY and (self.spotify is None or time.monotonic() < self._spotify_paused_until):
            return
        async with self.session_factory() as session:
            try:
                link = await session.get(TrackLink, (provider, external_id))
                if link is None or link.fetched_at is not None:
                    return
                match provider:
                    case Engine.DEEZER:
                        await self._resolve_deezer(session, link)
                    case Engine.SPOTIFY:
                        await self._resolve_spotify(session, link)
                    case Engine.YOUTUBE:
                        await self._resolve_youtube(session, link)
                    case Engine.SOUNDCLOUD:
                        await self._resolve_soundcloud(session, link)
                    case _:
                        pass
                link.fetched_at = datetime.now(timezone.utc)
                await session.commit()
            except SpotifyRateLimitException as e:
                # not the link's fault: leave it for a later pass
                await session.rollback()
                self._spotify_paused_until = time.monotonic() + e.retry_after
                logger.warning(f"spotify rate limit, leaving spotify links alone for {e.retry_after}s")
            except Exception as e:  # noqa: BLE001 — one dead id must not stop the rest
                await session.rollback()
                logger.warning(f"could not resolve {provider.value} {external_id}: {e!r}")
                link = await session.get(TrackLink, (provider, external_id))
                if link is not None:
                    link.attempts += 1
                    await session.commit()

    async def _resolve_deezer(self, session: AsyncSession, link: TrackLink):
        dz = await self.deezer.get(f"track/{link.external_id}")
        if dz is None:
            return
        link.raw_title, link.raw_artist = dz["title"], dz["artist"]["name"]
        # deezer may answer an old id with the track that replaced it
        await self._deezer_track(session, dz, link, MatchMethod.DIRECT)

    async def _resolve_spotify(self, session: AsyncSession, link: TrackLink):
        try:
            sp = await self._spotify_get(f"tracks/{link.external_id}")
        except SpotifyDataException:
            return
        link.raw_title = sp["name"]
        link.raw_artist = ", ".join(a["name"] for a in sp["artists"])

        sp_album = await self._spotify_get(f"albums/{sp['album']['id']}")
        upc = (sp_album.get("external_ids") or {}).get("upc")
        isrc = (sp.get("external_ids") or {}).get("isrc")

        dz = await self._deezer_by_isrc(isrc, upc, sp["name"])
        if dz is not None:
            track = await self._deezer_track(session, dz, link, MatchMethod.ISRC)
            album = await session.get(Album, track.album_id) if track.album_id else None
            if album is not None and upc and album.upc == upc:
                await self._link_album(session, Engine.SPOTIFY, sp_album["id"], album, MatchMethod.UPC)
            await self._link_spotify_artists(session, track, sp["artists"])
            return

        album = await self._spotify_album(session, sp_album)
        track = Track(
            title=sp["name"],
            isrc=isrc,
            duration_ms=sp.get("duration_ms"),
            explicit=sp.get("explicit"),
            album_id=album.id,
            disc_no=sp.get("disc_number"),
            track_no=sp.get("track_number"),
        )
        session.add(track)
        await session.flush()
        for position, a in enumerate(sp["artists"]):
            artist = await self._spotify_artist(session, a)
            session.add(TrackArtist(
                track_id=track.id, artist_id=artist.id,
                role=ArtistRole.MAIN if position == 0 else ArtistRole.FEAT,
                position=position
            ))
        link.track_id, link.match_method = track.id, MatchMethod.DIRECT

    async def _spotify_get(self, path: str) -> dict:
        async with self._spotify_lock:
            wait = self._spotify_last + SPOTIFY_INTERVAL - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            self._spotify_last = time.monotonic()
        return await self.spotify._get(path)

    async def _deezer_by_isrc(self, isrc: Optional[str], upc: Optional[str], title: str) -> Optional[dict]:
        if not isrc:
            return None
        dz = await self.deezer.get(f"track/isrc:{isrc}")
        if dz is None or not upc:
            return dz
        # one isrc sits on the single and on the album, deezer picks either:
        # take the one on the release the user actually had
        dz_album = await self.deezer.get(f"album/upc:{upc}")
        if dz_album is None or dz_album["id"] == dz["album"]["id"]:
            return dz
        for t in dz_album["tracks"]["data"]:
            if titles_match(t["title"], title):
                return await self.deezer.get(f"track/{t['id']}") or dz
        return dz

    async def _resolve_youtube(self, session: AsyncSession, link: TrackLink):
        if self.http is None:
            self.http = ClientSession()
        async with self.http.get(
                "https://www.youtube.com/oembed",
                params={"url": f"https://www.youtube.com/watch?v={link.external_id}", "format": "json"}
        ) as resp:
            # gone, private or not embeddable
            if resp.status in (400, 401, 403, 404):
                return
            resp.raise_for_status()
            data = await resp.json()
        author = data.get("author_name") or ""
        # "Artist - Topic" is youtube music's auto channel, named after the artist
        if author.endswith(" - Topic"):
            author = author[:-len(" - Topic")]
        link.raw_title, link.raw_artist = data["title"], author
        await self._resolve_by_name(session, link)

    async def _resolve_soundcloud(self, session: AsyncSession, link: TrackLink):
        try:
            preview = await self.soundcloud.get_track(link.external_id)
        except SoundCloudDataException:
            return
        link.raw_title, link.raw_artist = preview.title, preview.artist_name
        await self._resolve_by_name(session, link)

    async def _resolve_by_name(self, session: AsyncSession, link: TrackLink):
        dz = await self._deezer_by_name(link.raw_title, link.raw_artist)
        if dz is not None:
            await self._deezer_track(session, dz, link, MatchMethod.NAME)
            return

        # nothing like it on deezer: keep what the uploader called it
        track = Track(title=link.raw_title)
        session.add(track)
        await session.flush()
        if link.raw_artist:
            artist = await self._artist_by_name(session, link.raw_artist)
            session.add(TrackArtist(track_id=track.id, artist_id=artist.id))
        link.track_id, link.match_method = track.id, MatchMethod.DIRECT

    async def _deezer_by_name(self, title: str, artist_name: Optional[str]) -> Optional[dict]:
        for name, artist in name_candidates(title, artist_name):
            # a bare title with nobody to attribute it to is too weak
            if artist is None:
                continue
            query = f"{normalize_title(artist)} {normalize_title(name)}".strip()
            if not query:
                continue
            found = await self.deezer.get("search", q=query)
            for dz in (found or {}).get("data", []):
                if titles_match(name, dz["title"]) and artists_match(artist, dz["artist"]["name"]):
                    return await self.deezer.get(f"track/{dz['id']}")
        return None

    # deezer catalog

    async def _deezer_track(
            self,
            session: AsyncSession,
            dz: dict,
            via: Optional[TrackLink] = None,
            method: MatchMethod = MatchMethod.DIRECT
    ) -> Track:
        dz_link = await session.get(TrackLink, (Engine.DEEZER, str(dz["id"])))
        if dz_link is not None and dz_link.track_id is not None:
            track = await session.get(Track, dz_link.track_id)
        else:
            album = await self._deezer_album(session, dz["album"]["id"]) if dz.get("album") else None
            track = Track(
                title=dz["title"],
                isrc=dz.get("isrc") or None,
                duration_ms=dz["duration"] * 1000 if dz.get("duration") else None,
                explicit=dz.get("explicit_lyrics"),
                album_id=album.id if album else None,
                disc_no=dz.get("disk_number"),
                track_no=dz.get("track_position"),
            )
            session.add(track)
            await session.flush()

            contributors = dz.get("contributors") or [dz["artist"]]
            seen = set()
            for position, c in enumerate(contributors):
                artist = await self._deezer_artist(session, c)
                if artist.id in seen:
                    continue
                seen.add(artist.id)
                session.add(TrackArtist(
                    track_id=track.id, artist_id=artist.id,
                    role=ArtistRole.FEAT if c.get("role") == "Featured" else ArtistRole.MAIN,
                    position=position
                ))

            # the deezer id is a link of its own, whoever asked for it
            if dz_link is None:
                dz_link = TrackLink(
                    provider=Engine.DEEZER, external_id=str(dz["id"]),
                    raw_title=dz["title"], raw_artist=dz["artist"]["name"],
                    fetched_at=datetime.now(timezone.utc)
                )
                session.add(dz_link)
            dz_link.track_id, dz_link.match_method = track.id, MatchMethod.DIRECT

        if via is not None:
            via.track_id, via.match_method = track.id, method
        await session.flush()
        return track

    async def _deezer_album(self, session: AsyncSession, album_id: int) -> Optional[Album]:
        album_link = await session.get(AlbumLink, (Engine.DEEZER, str(album_id)))
        if album_link is not None:
            return await session.get(Album, album_link.album_id)

        dz = await self.deezer.get(f"album/{album_id}")
        if dz is None:
            return None

        album = await self._album_by_upc(session, dz.get("upc"))
        if album is None:
            album = Album(
                title=dz["title"],
                upc=dz.get("upc") or None,
                kind=DEEZER_KINDS.get(dz.get("record_type")),
                release_date=_parse_date(dz.get("release_date")),
                track_count=dz.get("nb_tracks"),
                cover_url=dz.get("cover_xl"),
            )
            session.add(album)
            await session.flush()

            contributors = dz.get("contributors") or ([dz["artist"]] if dz.get("artist") else [])
            seen = set()
            for position, c in enumerate(contributors):
                artist = await self._deezer_artist(session, c)
                if artist.id not in seen:
                    seen.add(artist.id)
                    session.add(AlbumArtist(album_id=album.id, artist_id=artist.id, position=position))

            for g in (dz.get("genres") or {}).get("data", []):
                genre = await self._genre(session, g["name"])
                session.add(AlbumGenre(album_id=album.id, genre_id=genre.id))

        await self._link_album(session, Engine.DEEZER, album_id, album, MatchMethod.DIRECT)
        return album

    async def _deezer_artist(self, session: AsyncSession, dz: dict) -> Artist:
        artist_link = await session.get(ArtistLink, (Engine.DEEZER, str(dz["id"])))
        if artist_link is not None:
            return await session.get(Artist, artist_link.artist_id)
        artist = Artist(name=dz["name"], image_url=dz.get("picture_xl"))
        session.add(artist)
        await session.flush()
        session.add(ArtistLink(
            provider=Engine.DEEZER, external_id=str(dz["id"]),
            artist_id=artist.id, match_method=MatchMethod.DIRECT
        ))
        return artist

    # spotify catalog, for what deezer does not have

    async def _spotify_album(self, session: AsyncSession, sp: dict) -> Album:
        album_link = await session.get(AlbumLink, (Engine.SPOTIFY, sp["id"]))
        if album_link is not None:
            return await session.get(Album, album_link.album_id)

        upc = (sp.get("external_ids") or {}).get("upc")
        album = await self._album_by_upc(session, upc)
        if album is None:
            images = sp.get("images") or []
            album = Album(
                title=sp["name"],
                upc=upc,
                kind=SPOTIFY_KINDS.get(sp.get("album_type")),
                release_date=_parse_date(sp.get("release_date")),
                track_count=sp.get("total_tracks"),
                cover_url=images[0]["url"] if images else None,
            )
            session.add(album)
            await session.flush()
            for position, a in enumerate(sp["artists"]):
                artist = await self._spotify_artist(session, a)
                session.add(AlbumArtist(album_id=album.id, artist_id=artist.id, position=position))

        await self._link_album(session, Engine.SPOTIFY, sp["id"], album, MatchMethod.DIRECT)
        return album

    async def _spotify_artist(self, session: AsyncSession, sp: dict) -> Artist:
        artist_link = await session.get(ArtistLink, (Engine.SPOTIFY, sp["id"]))
        if artist_link is not None:
            return await session.get(Artist, artist_link.artist_id)
        artist = await self._artist_by_name(session, sp["name"])
        session.add(ArtistLink(
            provider=Engine.SPOTIFY, external_id=sp["id"],
            artist_id=artist.id, match_method=MatchMethod.NAME
        ))
        await session.flush()
        return artist

    async def _link_spotify_artists(self, session: AsyncSession, track: Track, sp_artists: list[dict]):
        artists = (await session.execute(
            select(Artist).join(TrackArtist).where(TrackArtist.track_id == track.id)
        )).scalars().all()
        for a in sp_artists:
            if await session.get(ArtistLink, (Engine.SPOTIFY, a["id"])) is not None:
                continue
            same = next((x for x in artists if normalize_title(x.name) == normalize_title(a["name"])), None)
            if same is not None:
                session.add(ArtistLink(
                    provider=Engine.SPOTIFY, external_id=a["id"],
                    artist_id=same.id, match_method=MatchMethod.NAME
                ))
        await session.flush()

    # shared

    async def _album_by_upc(self, session: AsyncSession, upc: Optional[str]) -> Optional[Album]:
        if not upc:
            return None
        return (await session.execute(select(Album).where(Album.upc == upc))).scalar_one_or_none()

    async def _link_album(
            self,
            session: AsyncSession,
            provider: Engine,
            external_id: int | str,
            album: Album,
            method: MatchMethod
    ):
        if await session.get(AlbumLink, (provider, str(external_id))) is None:
            session.add(AlbumLink(
                provider=provider, external_id=str(external_id),
                album_id=album.id, match_method=method
            ))
            await session.flush()

    async def _artist_by_name(self, session: AsyncSession, name: str) -> Artist:
        artist = (await session.execute(
            select(Artist).where(func.lower(Artist.name) == name.lower()).order_by(Artist.id).limit(1)
        )).scalar_one_or_none()
        if artist is None:
            artist = Artist(name=name)
            session.add(artist)
            await session.flush()
        return artist

    async def _genre(self, session: AsyncSession, name: str) -> Genre:
        genre = (await session.execute(select(Genre).where(Genre.name == name))).scalar_one_or_none()
        if genre is None:
            genre = Genre(name=name)
            session.add(genre)
            await session.flush()
        return genre
