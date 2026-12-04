from typing import AsyncIterator

from dishka import Provider, Scope, provide
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.bot.utils.admin_notify import notify_admins
from app.catalog import CatalogResolver
from app.config.settings import settings
from app.database.core import create_engine, create_session_factory
from app.database.repositories import UserRepository, TrackRepository, DynamicSettingsRepository, \
    DeliveryRepository
from app.modules.musicocean.enums import Engine
from app.modules.musicocean_tg import TelegramMusicOceanClient


class TelegramMusicOceanClientProvider(Provider):
    @provide(scope=Scope.APP)
    async def provide_deezer_client(
            self,
            session_factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[TelegramMusicOceanClient]:
        musicocean = TelegramMusicOceanClient(
            channel_id=settings.telegram.channel_id,
            bot_token=settings.bot.token.get_secret_value(),
            workers=list(map(lambda x: x.get_secret_value(), settings.telegram.workers)),
            watermark=settings.local.watermark
        )

        async with session_factory() as session:
            dynamic = await DynamicSettingsRepository(session).get()
        renewed_arl = dynamic.deezer_arl if dynamic else None

        async def save_deezer_arl(arl: str):
            async with session_factory() as session:
                await DynamicSettingsRepository(session).update(deezer_arl=arl)
            await notify_admins(
                musicocean.main, settings.telegram.admins,
                "🟢 <b>Deezer</b>: the ARL had died, logged in again and got a fresh one."
            )

        async def report_deezer_auth_lost():
            await notify_admins(
                musicocean.main, settings.telegram.admins,
                "🔴 <b>Deezer</b>: the ARL is dead and logging in again failed, every download fails.\n"
                "Check <code>DEEZER__LOGIN</code>/<code>DEEZER__PASSWORD</code> or put a fresh ARL "
                "into <code>DEV__ARL</code> and restart the bot."
            )

        await musicocean.setup_deezer(
            login=settings.deezer.login.get_secret_value(),
            password=settings.deezer.password.get_secret_value(),
            # the one renewed by the bot is newer than the one in .env
            saved_arls=[renewed_arl, settings.dev.arl],
            on_arl_renewed=save_deezer_arl,
            on_auth_lost=report_deezer_auth_lost
        )

        await musicocean.setup_soundcloud()

        await musicocean.setup_youtube()

        await musicocean.setup_spotify(
            client_id=settings.spotify.client_id.get_secret_value(),
            client_secret=settings.spotify.client_secret.get_secret_value(),
        )

        if settings.engines.is_enabled(Engine.YANDEX):
            await musicocean.setup_yandex(
                token=settings.yandex.token.get_secret_value(),
                proxy=settings.yandex.proxy.get_secret_value() if settings.yandex.proxy else None,
            )

        await musicocean.setup_lastfm(
            api_token=settings.lastfm.api_key.get_secret_value(),
        )

        await musicocean.checkup()

        yield musicocean

        # await client.close()

    @provide(scope=Scope.APP)
    async def provide_catalog_resolver(
            self,
            session_factory: async_sessionmaker[AsyncSession],
            musicocean: TelegramMusicOceanClient
    ) -> AsyncIterator[CatalogResolver]:
        resolver = CatalogResolver(
            session_factory,
            spotify=musicocean.spotify,
            soundcloud=musicocean.soundcloud
        )
        resolver.start()
        yield resolver
        await resolver.close()


class DatabaseProvider(Provider):
    @provide(scope=Scope.APP)
    def get_engine(self) -> AsyncEngine:
        return create_engine(settings.database.url)

    @provide(scope=Scope.APP)
    def get_session_factory(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        return create_session_factory(engine)

    @provide(scope=Scope.REQUEST)
    async def get_session(self, factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    @provide(scope=Scope.REQUEST)
    def get_user_repository(self, session: AsyncSession) -> UserRepository:
        return UserRepository(session)

    @provide(scope=Scope.REQUEST)
    def get_track_repository(self, session: AsyncSession) -> TrackRepository:
        return TrackRepository(session)

    @provide(scope=Scope.REQUEST)
    def get_delivery_repository(self, session: AsyncSession, resolver: CatalogResolver) -> DeliveryRepository:
        return DeliveryRepository(session, resolver)

    @provide(scope=Scope.REQUEST)
    def get_dynamic_settings_repository(self, session: AsyncSession) -> DynamicSettingsRepository:
        return DynamicSettingsRepository(session)
