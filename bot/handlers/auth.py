""" /auth and /fullauth handlers.

Owner-only commands that modify the runtime permission lists.
Both accept one or more space-separated Telegram user IDs.
"""

from __future__ import annotations

import logging

from telethon import TelegramClient, events

from utils.security import (
    Permission,
    get_permission,
    add_authorized,
    add_full_auth,
)

logger = logging.getLogger(__name__)


def _parse_ids(text: str) -> list[int]:
    """Extract integer IDs from the message body after the command."""
    parts = text.split()[1:]  # drop /auth itself
    ids: list[int] = []
    for part in parts:
        try:
            ids.append(int(part))
        except ValueError:
            continue
    return ids


def register(client: TelegramClient) -> None:

    # ---- /auth ----
    @client.on(events.NewMessage(pattern=r"/auth(?:@\S+)?"))
    async def _auth(event: events.NewMessage.Event) -> None:
        uid = event.sender_id
        if not has_perm(uid):
            return

        ids = _parse_ids(event.raw_text)
        if not ids:
            await event.reply("Usage: /auth `111111 222222 333333`")
            return

        added = add_authorized(*ids)
        if added:
            msg = "Authorized: " + ", ".join(str(i) for i in added)
            logger.info("Owner %d authorized: %s", uid, added)
        else:
            msg = "No new users added (already authorized or invalid)."
        await event.reply(msg)

    # ---- /fullauth ----
    @client.on(events.NewMessage(pattern=r"/fullauth(?:@\S+)?"))
    async def _fullauth(event: events.NewMessage.Event) -> None:
        uid = event.sender_id
        if not has_perm(uid):
            return

        ids = _parse_ids(event.raw_text)
        if not ids:
            await event.reply("Usage: /fullauth `111111 222222 333333`")
            return

        added = add_full_auth(*ids)
        if added:
            msg = "Full-auth granted: " + ", ".join(str(i) for i in added)
            logger.info("Owner %d full-authed: %s", uid, added)
        else:
            msg = "No new users added (already full-auth or invalid)."
        await event.reply(msg)


def has_perm(uid: int) -> bool:
    return get_permission(uid) >= Permission.OWNER
