import asyncio
import re
from typing import Optional

from aiohttp import ClientSession
from curl_cffi.requests import AsyncSession

from app.config.settings import settings
from app.modules.musicocean.engines.shared.base_client import BaseEngineClient
from app.modules.musicocean.engines.soundcloud.constants import API_URL, HEADERS
from app.modules.musicocean.engines.soundcloud.enums.api_method import SoundCloudAPIMethod
from app.modules.musicocean.engines.soundcloud.exceptions import SoundCloudAPIException, SoundCloudDataException, \
    SoundCloudAuthException, SoundCloudSnippetException
from app.modules.musicocean.engines.soundcloud.models import (
    SoundCloudTrackPreview,
    SoundCloudTrack,
    SoundCloudAlbum,
    SoundCloudPlaylist
)
from app.modules.musicocean.engines.soundcloud.models.soundcloud_artist import SoundCloudArtist
from app.modules.musicocean.enums import Engine
from app.modules.musicocean.utils.id3 import write_mp3_tags


class SoundCloudClient(BaseEngineClient):
    session: ClientSession | None
    antibot_session: AsyncSession | None
    client_id: str | None

    def __init__(self):
        self.client_id = None
        self.session = None
        self.antibot_session = None

    async def _get_client_id(self) -> str:
        if settings.dev.enabled and settings.dev.client_id:
            return settings.dev.client_id

        async with self.session.get("https://soundcloud.com") as resp:
            text = await resp.text()
            matches = re.findall(
                r"(https://a-v2\.sndcdn\.com/assets/0-[^.]+\.js)",
                text
            )
            if not matches:
                raise SoundCloudAuthException('Cannot fetch client id from SoundCloud')
            url = matches[0]
        async with self.session.get(url) as resp:
            text = await resp.text()
            client_id = re.search(
                r"client_id:\"([^\"]+)\"",
                text
            )
            if not client_id:
                raise SoundCloudAuthException('Cannot fetch client id from SoundCloud')
        return client_id.group(1)

    async def setup(self):
        self.session = ClientSession(
            raise_for_status=True,
            headers=HEADERS
        )
        self.antibot_session = AsyncSession(
            headers=HEADERS,
            impersonate="firefox133"
        )
        self.client_id = await self._get_client_id()

    async def _api_request(
            self,
            method: SoundCloudAPIMethod,
            path: str | None = None,
            antibot: bool = False,
            **kwargs
    ) -> dict:
        url = f"{API_URL}/{method.value}{'/' + path if path else ''}?client_id={self.client_id}"

        if not antibot:
            async with self.session.get(
                    url=url,
                    params=kwargs,
            ) as resp:
                raw_data = await resp.json()
        else:
            resp = await self.antibot_session.get(
                url=url,
                params=kwargs,
            )
            raw_data = resp.json()

        if "error" in raw_data:
            raise SoundCloudAPIException(raw_data['error'])
        return raw_data

    async def get_track(self, track_id: int | str) -> SoundCloudTrackPreview:
        # /tracks/<id>, the same shape download_track already uses: passing the
        # id as a query parameter asks for a track list and gets a 4xx
        raw_track = await self._api_request(
            method=SoundCloudAPIMethod.GET_TRACK,
            path=str(track_id),
            antibot=True
        )
        # a deleted track comes back as an empty object, not as an error
        if not raw_track.get("id"):
            raise SoundCloudDataException(f"no track {track_id}")
        return SoundCloudTrackPreview.from_dict(raw_track)

    async def search_tracks(self, query: str) -> list[SoundCloudTrackPreview]:
        raw_data = await self._api_request(
            method=SoundCloudAPIMethod.SEARCH_TRACKS,
            q=query
        )
        return [SoundCloudTrackPreview.from_dict(raw_track) for raw_track in raw_data["collection"]]

    async def search_albums(self, query: str) -> list[SoundCloudAlbum]:
        raw_data = await self._api_request(
            method=SoundCloudAPIMethod.SEARCH_ALBUMS,
            q=query
        )
        return [SoundCloudAlbum.from_dict(raw_album) for raw_album in raw_data["collection"]]

    async def search_playlists(self, query: str) -> list[SoundCloudPlaylist]:
        raw_data = await self._api_request(
            method=SoundCloudAPIMethod.SEARCH_PLAYLISTS,
            q=query
        )
        return [SoundCloudPlaylist.from_dict(raw_playlist) for raw_playlist in raw_data["collection"]]

    async def search_artists(self, query: str) -> list[SoundCloudArtist]:
        raw_data = await self._api_request(
            method=SoundCloudAPIMethod.SEARCH_ARTISTS,
            q=query
        )
        return [SoundCloudArtist.from_dict(raw_artist) for raw_artist in raw_data["collection"]]

    async def get_album(self, album_id: int) -> SoundCloudAlbum:
        raw_album = await self._api_request(
            method=SoundCloudAPIMethod.GET_ALBUM,
            path=str(album_id)
        )
        return SoundCloudAlbum.from_dict(raw_album)

    async def get_album_tracks(self, album_id: int) -> list[SoundCloudTrackPreview]:
        raw_album = await self._api_request(
            method=SoundCloudAPIMethod.GET_ALBUM,
            path=str(album_id)
        )
        return [SoundCloudTrackPreview.from_dict(raw_track) for raw_track in raw_album["tracks"] if
                "title" in raw_track]

    async def get_artist(self, artist_id: int) -> SoundCloudArtist:
        raw_artist = await self._api_request(
            method=SoundCloudAPIMethod.GET_ARTIST,
            path=str(artist_id)
        )
        return SoundCloudArtist.from_dict(raw_artist)

    async def get_artist_tracks(self, artist_id: int) -> list[SoundCloudTrackPreview]:
        raw_artist = await self._api_request(
            method=SoundCloudAPIMethod.GET_ARTIST,
            path=f"{artist_id}/tracks",
            antibot=True  # okay i really don't understand SC's logic
        )
        return [SoundCloudTrackPreview.from_dict(raw_track) for raw_track in raw_artist["collection"] if
                "title" in raw_track]

    async def get_playlist(self, playlist_id: int) -> SoundCloudPlaylist:
        raw_playlist = await self._api_request(
            method=SoundCloudAPIMethod.GET_PLAYLIST,
            path=str(playlist_id)
        )
        return SoundCloudArtist.from_dict(raw_playlist)

    async def get_playlist_tracks(self, playlist_id: int) -> list[SoundCloudTrackPreview]:
        raw_playlist = await self._api_request(
            method=SoundCloudAPIMethod.GET_PLAYLIST,
            path=str(playlist_id)
        )
        return [SoundCloudTrackPreview.from_dict(raw_track) for raw_track in raw_playlist["tracks"] if
                "title" in raw_track]

    async def download_track(self, track_id: int, watermark: Optional[str] = None) -> SoundCloudTrack:
        raw_data = await self._api_request(
            method=SoundCloudAPIMethod.GET_TRACK,
            path=str(track_id),
            antibot=True
        )

        track = SoundCloudTrack.from_dict(raw_data)

        transcodings = raw_data["media"]["transcodings"]
        transcoding = next(
            (
                x for x in transcodings
                if x["format"]["protocol"] == "progressive" and not x.get("snipped")
            ),
            None
        )
        if not transcoding:
            # go+ / snip-policy tracks expose nothing but a 30s preview to us
            if raw_data.get("policy") == "SNIP" or any(x.get("snipped") for x in transcodings):
                raise SoundCloudSnippetException(track.title, track.artist_name)
            raise SoundCloudDataException('No transcoding available for this track')
        async with self.session.get(f"{transcoding['url']}?client_id={self.client_id}") as resp:
            stream_url = (await resp.json())["url"]
        async with self.session.get(stream_url) as resp:
            source = b''
            async for chunk in resp.content.iter_chunked(1024):
                source += chunk

        if track.cover_url:
            cover_url = track.cover_url
            large_cover_url = cover_url.replace("-t300x300.", "-t500x500.")
            async with self.session.get(large_cover_url) as resp:
                if resp.ok:
                    track.cover = await resp.read()
            if track.cover is None and large_cover_url != cover_url:
                async with self.session.get(cover_url) as resp:
                    if resp.ok:
                        track.cover = await resp.read()

        track.content = await asyncio.to_thread(
            write_mp3_tags,
            track=track,
            source=source,
            watermark=watermark
        )

        return track

    async def close(self):
        await self.session.close()
