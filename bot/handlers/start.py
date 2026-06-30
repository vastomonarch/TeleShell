""" /start handler.

Welcomes the user and offers the Browse Files button.
Unauthorized users see the rejection message and nothing else.
"""

from __future__ import annotations

import logging

from telethon import TelegramClient, events
from telethon.tl.types import KeyboardButtonCallback

from utils.security import Permission, get_permission
from handlers.browse import open_browse

logger = logging.getLogger(__name__)

# Rejection text for unauthorized visitors.
REJECT_TEXT = (
    "«I have peered into your future... and it is empty.\n"
    "You do not have the thing i seek.»"
)

WELCOME_TEXT = (
    "**TeleShell** — VPS Filesystem Browser\n\n"
    "I can browse directories and download files from the server.\n\n"
    "• Browse any folder via inline buttons\n"
    "• Download any file type directly to Telegram\n"
    "• Access is owner-controlled and secure\n\n"
    "Use /help for a full command reference."
)


def register(client: TelegramClient) -> None:
    """Register /start and the Browse Files callback."""

    @client.on(events.NewMessage(pattern=r"/start(?:@\S+)?$"))
    async def _start(event: events.NewMessage.Event) -> None:
        uid = event.sender_id
        perm = get_permission(uid)

        if perm == Permission.NONE:
            await event.reply(REJECT_TEXT)
            logger.info("Rejected unauthorised /start from %d", uid)
            return

        logger.info("/start from %d (perm=%s)", uid, perm.name)

        # Build inline keyboard with Browse Files button.
        keyboard = [[KeyboardButtonCallback(
            "📁 Browse Files",
            data=b"browse:0",  # triggers the browse handler
        )]]

        await event.reply(WELCOME_TEXT, buttons=keyboard)

    # Handle the Browse Files button click (data = "browse:0").
    @client.on(events.CallbackQuery(data=b"browse:0"))
    async def _browse_button(event: events.CallbackQuery.Event) -> None:
        uid = event.sender_id
        if get_permission(uid) == Permission.NONE:
            await event.answer(REJECT_TEXT, alert=True)
            return
        await open_browse(event, uid)
