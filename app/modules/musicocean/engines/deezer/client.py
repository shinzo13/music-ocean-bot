import asyncio
import json
import re
import time
from typing import Awaitable, Callable, Optional

from aiohttp import ClientSession, ClientResponseError

from app.config.log import get_logger
from app.modules.musicocean.engines.deezer.constants import *
from app.modules.musicocean.engines.deezer.enums import DeezerAPIMethod
from app.modules.musicocean.engines.deezer.exceptions import DeezerDataException, DeezerException, DeezerAPIException
from app.modules.musicocean.engines.deezer.models import DeezerTrack, DeezerTrackPreview, DeezerAlbum, DeezerPlaylist, \
    DeezerArtist
from app.modules.musicocean.engines.deezer.utils import decrypt_track, get_arl
from app.modules.musicocean.engines.shared.base_client import BaseEngineClient
from app.modules.musicocean.enums import Engine
from app.modules.musicocean.enums.entity_type import EntityType
from app.modules.musicocean.utils.id3 import write_mp3_tags

logger = get_logger(__name__)


class DeezerClient(BaseEngineClient):
    # logging in for a new arl is the one call deezer could block us for, so
    # the saved arls go first and a login happens at most once in this window
    LOGIN_COOLDOWN = 3600

    def __init__(
            self,
            login: str,
            password: str,
            saved_arls: Optional[list[str]] = None,
            proxies: dict[str, str] = None,  # TODO
            on_arl_renewed: Optional[Callable[[str], Awaitable[None]]] = None,
            on_auth_lost: Optional[Callable[[], Awaitable[None]]] = None
    ):
        self.login = login
        self.password = password
        self.saved_arls = list(dict.fromkeys(a for a in saved_arls or [] if a))
        self.on_arl_renewed = on_arl_renewed
        self.on_auth_lost = on_auth_lost
        self.auth_lost = False

        self.session = None
        self.arl = None
        self.license_token = None
        self._login_lock = asyncio.Lock()
        self._last_login: Optional[float] = None

    async def setup(self):
        self.session = ClientSession(
            headers=HEADERS,
            raise_for_status=True
        )
        for arl in self.saved_arls:
            self._use_arl(arl)
            if await self._load_user():
                self.auth_lost = False
                return
        await self._renew_arl()

    def _use_arl(self, arl: str):
        self.arl = arl
        # cookies a guest session picked up must not outlive its arl
        self.session.cookie_jar.clear()
        self.session.cookie_jar.update_cookies({'arl': arl, 'comeback': '1'})

    async def _load_user(self) -> bool:
        async with self.session.get(USERDATA_URL) as resp:
            user = (await resp.json())['results']['USER']
        self.license_token = user['OPTIONS']['license_token']
        # a dead arl is not an error to deezer: it quietly answers as a guest,
        # whose license token gets 403 on every track
        return bool(int(user.get('USER_ID') or 0))

    async def _refresh_license_token(self):
        if await self._load_user():
            self.auth_lost = False
            return
        await self._renew_arl()

    async def _renew_arl(self):
        async with self._login_lock:
            # another download may have renewed it while this one waited
            if self.arl and await self._load_user():
                return
            if self._last_login is not None and time.monotonic() - self._last_login < self.LOGIN_COOLDOWN:
                await self._report_auth_lost()
                return
            self._last_login = time.monotonic()

            logger.warning("deezer answers as a guest, logging in for a fresh arl")
            try:
                arl = await get_arl(self.login, self.password)
            except Exception as e:
                logger.error(f"deezer login failed: {e!r}")
                arl = None
            if arl:
                self._use_arl(arl)
                if await self._load_user():
                    self.auth_lost = False
                    logger.info("deezer arl renewed")
                    if self.on_arl_renewed:
                        try:
                            await self.on_arl_renewed(arl)
                        except Exception as e:
                            logger.warning(f"could not save the renewed deezer arl: {e!r}")
                    return
            await self._report_auth_lost()

    async def _report_auth_lost(self):
        logger.error("deezer answers as a guest and logging in again did not help, put a fresh arl into DEV__ARL")
        if self.auth_lost:
            return
        self.auth_lost = True
        if self.on_auth_lost:
            try:
                await self.on_auth_lost()
            except Exception as e:
                logger.warning(f"could not report the lost deezer auth: {e!r}")

    async def _api_request(
            self,
            method: DeezerAPIMethod,
            **kwargs
    ) -> dict:
        # deezer treats a bare "0" as an empty parameter and 500s; quoting it
        # turns it back into a normal term
        if kwargs.get("q") == "0":
            kwargs["q"] = '"0"'
        async with self.session.get(
                f"{API_URL}/{method}",
                params=kwargs
        ) as resp:
            raw_data = await resp.json()
            if "error" in raw_data:
                raise DeezerAPIException(raw_data["error"])
            return raw_data["data"]

    async def _get_entity(
            self,
            entity_type: EntityType,
            entity_id: int
    ) -> dict:
        async with self.session.get(
                f"{API_URL}/{entity_type.value}/{entity_id}"
        ) as resp:
            raw_data = await resp.json()
            if "error" in raw_data:
                match raw_data["error"]["type"]:
                    case "DataException":
                        raise DeezerDataException("No data for entity was found")
                    case _:  # TODO other
                        raise DeezerException(raw_data["error"]["message"])

            return raw_data

    async def _get_entity_tracks(
            self,
            entity_type: EntityType,
            entity_id: int
    ) -> list[DeezerTrack]:
        async with self.session.get(
                f"{API_URL}/{entity_type.value}/{entity_id}/tracks"
        ) as resp:
            raw_data = await resp.json()
            if "error" in raw_data:
                match raw_data["error"]["type"]:
                    case "DataException":
                        raise DeezerDataException("No data for entity was found")
                    case _:  # TODO other
                        raise DeezerException(raw_data["error"]["message"])

            # patching for COVER_URL костыль пиздец епта
            raw_data = [raw_track | {entity_type.value: {"id": entity_id}} for raw_track in raw_data["data"]]
            return [DeezerTrackPreview.from_dict(raw_track) for raw_track in raw_data]

    async def get_track(self, track_id: int | str) -> DeezerTrackPreview:
        # /track/<id>, not /track?q=<id>: the query form answers
        # "Unknown path components" for every track there has ever been
        async with self.session.get(f"{API_URL}/{DeezerAPIMethod.GET_TRACK}/{track_id}") as resp:
            raw_track = await resp.json()
        if "error" in raw_track:
            raise DeezerAPIException(raw_track["error"])
        return DeezerTrackPreview.from_dict(raw_track)

    async def get_track_by_isrc(self, isrc: str) -> Optional[DeezerTrackPreview]:
        async with self.session.get(f"{API_URL}/track/isrc:{isrc}") as resp:
            raw_track = await resp.json()
        if "error" in raw_track:
            return None
        return DeezerTrackPreview.from_dict(raw_track)

    async def search_tracks(self, query: str) -> list[DeezerTrackPreview]:
        raw_data = await self._api_request(
            method=DeezerAPIMethod.SEARCH_TRACKS,
            q=query
        )
        return [DeezerTrackPreview.from_dict(raw_track) for raw_track in raw_data]

    async def search_albums(self, query: str) -> list[DeezerAlbum]:
        raw_data = await self._api_request(
            method=DeezerAPIMethod.SEARCH_ALBUMS,
            q=query
        )
        return [DeezerAlbum.from_dict(raw_album) for raw_album in raw_data]

    async def search_playlists(self, query: str) -> list[DeezerPlaylist]:
        raw_data = await self._api_request(
            method=DeezerAPIMethod.SEARCH_PLAYLISTS,
            q=query
        )
        return [DeezerPlaylist.from_dict(raw_playlist) for raw_playlist in raw_data]

    async def search_artists(self, query: str) -> list[DeezerArtist]:
        raw_data = await self._api_request(
            method=DeezerAPIMethod.SEARCH_ARTISTS,
            q=query
        )
        return [DeezerArtist.from_dict(raw_artist) for raw_artist in raw_data]

    async def get_album(self, album_id: int):
        return DeezerAlbum.from_dict(
            await self._get_entity(EntityType.ALBUM, album_id)
        )

    async def get_album_tracks(self, album_id: int):
        return await self._get_entity_tracks(EntityType.ALBUM, album_id)

    async def get_artist(self, artist_id: int):
        return DeezerArtist.from_dict(
            await self._get_entity(EntityType.ARTIST, artist_id)
        )

    async def get_artist_tracks(self, artist_id: int):
        # very different from other entities so cant use _get_entity_tracks
        raw_data = await self._api_request(
            DeezerAPIMethod.GET_ARTIST_TRACKS.format(artist_id=artist_id)
        )
        return [DeezerTrackPreview.from_dict(raw_track) for raw_track in raw_data]

    async def get_playlist(self, playlist_id: int):
        return DeezerPlaylist.from_dict(
            await self._get_entity(EntityType.PLAYLIST, playlist_id)
        )

    async def get_playlist_tracks(self, playlist_id: int):
        return await self._get_entity_tracks(EntityType.PLAYLIST, playlist_id)

    async def _get_client_track(self, track_id: int):
        async with self.session.get(
                ITEM_URL.format(
                    type="track",
                    id=track_id
                )
        ) as resp:
            match = re.search(DATA_PATTERN, await resp.text(), re.DOTALL).group(1)
        return DeezerTrack.from_dict(json.loads(match)["DATA"])

    async def _get_track_url(self, track_token: str) -> str:
        try:
            return await self._request_track_url(track_token)
        except ClientResponseError as e:
            if e.status == 403:
                # the arl may have died since the last check
                await self._refresh_license_token()
            if e.status != 401:
                raise
        # the license token goes stale long before the arl does: get_url starts
        # answering 401 while everything else keeps working
        logger.info("deezer get_url answered 401, refreshing the license token")
        await self._refresh_license_token()
        return await self._request_track_url(track_token)

    async def _request_track_url(self, track_token: str) -> str:
        async with self.session.post(
                MEDIA_URL,
                json={
                    'license_token': self.license_token,
                    'media': [{'type': "FULL", "formats": [{
                        "cipher": "BF_CBC_STRIPE",
                        "format": "MP3_128"
                    }]}],
                    'track_tokens': [track_token]
                }
        ) as resp:
            data = await resp.json()
        url = data['data'][0]['media'][0]['sources'][0]['url']
        return url

    async def _download_audio(self, track: DeezerTrack):
        track_url = await self._get_track_url(track.track_token)
        async with self.session.get(track_url) as resp:
            return await decrypt_track(resp, track.id)

    async def _download_cover(self, cover_url: str):
        async with self.session.get(cover_url, params={"size": "xl"}) as resp:
            resp.raise_for_status()
            return await resp.read()

    async def download_track(
            self,
            track_id: int,
            watermark: Optional[str] = None
    ) -> DeezerTrack:
        track = await self._get_client_track(track_id)

        # TODO: country restriction handling

        # maybe this will be a bit faster...
        source, cover = await asyncio.gather(
            self._download_audio(track),
            self._download_cover(track.cover_url)
        )

        track.cover = cover
        track.content = await asyncio.to_thread(
            write_mp3_tags,
            track=track,
            source=source,
            watermark=watermark
        )

        return track

    async def close(self):
        await self.session.close()
