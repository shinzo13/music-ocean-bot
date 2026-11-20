from aiogram import Bot
from aiogram.types import Chat, User

from app.bot.utils.get_engine_emoji import get_engine_emoji
from app.config.log import get_logger
from app.modules.musicocean.enums import Engine

logger = get_logger(__name__)

ENGINE_NAMES = {
    Engine.DEEZER: "Deezer",
    Engine.SOUNDCLOUD: "SoundCloud",
    Engine.YOUTUBE: "YouTube",
    Engine.SPOTIFY: "Spotify",
    Engine.YANDEX: "Yandex Music",
}


def _format_user(user: User | Chat) -> str:
    if user.username:
        return "@" + user.username
    # anonymous sender is a Chat (channel) — it has a title, not first/last name
    if isinstance(user, Chat):
        return f"{user.title or user.id} (channel)"
    last = f" {user.last_name}" if user.last_name else ""
    return f"<a href='tg://user?id={user.id}'>{user.first_name}{last}</a>"


def _format(engine: Engine, artist_name: str, title: str, entity_id: int | str,
            user: User | Chat, id_label: str = "Track ID") -> str:
    name = f"{artist_name} - {title}" if artist_name else title
    return (
        f"<blockquote><b><i>{name}</i></b></blockquote>\n\n"
        f"• <b>Engine</b>: {get_engine_emoji(engine)}  <code>{ENGINE_NAMES[engine]}</code>\n"
        f"• <b>{id_label}</b>: <code>{entity_id}</code>\n"
        f"• <b>Downloaded by</b>: {_format_user(user)}"
    )


async def notify_admins(bot: Bot, admins: list[int], text: str) -> None:
    for admin_id in admins:
        try:
            await bot.send_message(admin_id, text)
        except Exception as e:
            logger.warning(f"admin notify failed #{admin_id}: {e}")


async def notify_admins_track(
        bot: Bot,
        admins: list[int],
        engine: Engine,
        artist_name: str,
        title: str,
        track_id: int | str,
        user: User | Chat
) -> None:
    await notify_admins(bot, admins, _format(engine, artist_name, title, track_id, user))


async def notify_admins_group(
        bot: Bot,
        admins: list[int],
        engine: Engine,
        artist_name: str,
        title: str,
        entity_id: int | str,
        user: User | Chat,
        id_label: str = "Entity ID"
) -> None:
    # one notification for the whole album/playlist — id is the album/playlist
    # id, so it must not be labelled "Track ID"
    await notify_admins(bot, admins, _format(engine, artist_name, title, entity_id, user, id_label))
