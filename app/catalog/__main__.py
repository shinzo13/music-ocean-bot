"""Resolves every pending track link once and infers batches. The bot does the
same in the background; this is for a run by hand:

    uv run python -m app.catalog [--no-spotify]
"""
import asyncio
import sys

from app.catalog.resolver import CatalogResolver
from app.config.log import get_logger, setup_logging
from app.config.settings import settings
from app.database.core import create_engine, create_session_factory
from app.modules.musicocean.engines.soundcloud import SoundCloudClient
from app.modules.musicocean.engines.spotify.client import SpotifyClient

setup_logging(level="INFO")
logger = get_logger(__name__)


async def main():
    engine = create_engine(settings.database.url)

    soundcloud = SoundCloudClient()
    await soundcloud.setup()
    # spotify links are left pending without it
    spotify = None
    if "--no-spotify" not in sys.argv:
        spotify = SpotifyClient(
            client_id=settings.spotify.client_id.get_secret_value(),
            client_secret=settings.spotify.client_secret.get_secret_value(),
            yt=None
        )
        await spotify.setup()

    resolver = CatalogResolver(create_session_factory(engine), spotify=spotify, soundcloud=soundcloud)
    try:
        await resolver.resolve_pending()
    finally:
        await resolver.close()
        await soundcloud.close()
        if spotify:
            await spotify.close()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
