""" /help handler.

Lists every command with a short description.
"""

from __future__ import annotations

import logging

from telethon import TelegramClient, events

from utils.security import Permission, get_permission

logger = logging.getLogger(__name__)

HELP_TEXT = (
    "**Available Commands**\n\n"
    "/start — Welcome message and quick-access browse button\n"
    "/help — This message\n"
    "ls — List current directory contents\n"
    "/auth `<id> ...` — Authorize users *(owner only)*\n"
    "/fullauth `<id> ...` — Grant full authorization *(owner only)*\n\n"
    "**Filesystem Browser**\n\n"
    "Tap **Browse Files** or type `ls` to open the inline browser.\n"
    "Navigate folders, go up a level, and tap any file to download it.\n\n"
    "_Additional filesystem management capabilities are planned "
    "but currently unavailable._"
)


def register(client: TelegramClient) -> None:

    @client.on(events.NewMessage(pattern=r"/help(?:@\S+)?$"))
    async def _help(event: events.NewMessage.Event) -> None:
        uid = event.sender_id
        if get_permission(uid) == Permission.NONE:
            return  # silent ignore
        logger.info("/help from %d", uid)
        await event.reply(HELP_TEXT)
