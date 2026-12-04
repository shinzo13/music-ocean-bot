import asyncio
import time
from typing import Optional

from aiohttp import ClientSession

from app.config.log import get_logger

logger = get_logger(__name__)

API_URL = "https://api.deezer.com"

# deezer allows 50 requests per 5 seconds
MIN_INTERVAL = 0.11
QUOTA_EXCEEDED = 4
NO_DATA = 800


class DeezerPublicAPI:
    """The public api: no arl, so the catalog never competes with downloads
    for the logged in session."""

    def __init__(self):
        self.session: Optional[ClientSession] = None
        self._lock = asyncio.Lock()
        self._last_request = 0.0

    async def get(self, path: str, **params) -> Optional[dict]:
        """None when deezer has no such object."""
        if self.session is None:
            self.session = ClientSession()
        for attempt in range(5):
            async with self._lock:
                wait = self._last_request + MIN_INTERVAL - time.monotonic()
                if wait > 0:
                    await asyncio.sleep(wait)
                self._last_request = time.monotonic()
            async with self.session.get(f"{API_URL}/{path}", params=params) as resp:
                data = await resp.json(content_type=None)
            error = data.get("error") if isinstance(data, dict) else None
            if not error:
                return data
            if error.get("code") == NO_DATA:
                return None
            if error.get("code") == QUOTA_EXCEEDED:
                await asyncio.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"deezer {path}: {error}")
        raise RuntimeError(f"deezer {path}: quota still exceeded")

    async def close(self):
        if self.session:
            await self.session.close()
