"""TeleShell — entry point.

Initialises the Telethon client, registers all handlers, and starts
polling.  Import order matters: handlers register themselves as side
effects of their ``register()`` calls.

Usage:
    python main.py
"""

from __future__ import annotations

import asyncio
import logging
import sys

from telethon import TelegramClient

from config import BOT_TOKEN, API_ID, API_HASH

# ── Logging ──────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("teleshell")


# ── Client ───────────────────────────────────────────────────────────

def build_client() -> TelegramClient:
    """Create and return the Telethon client."""
    return TelegramClient("teleshell", api_id=API_ID, api_hash=API_HASH)


# ── Handler registration ─────────────────────────────────────────────

def register_handlers(client: TelegramClient) -> None:
    """Import and register every handler module.

    Adding a new command = create a handler module with a ``register()``
    function and add one line here.
    """
    from handlers import start, help, auth, browse  # noqa: F811

    start.register(client)
    help.register(client)
    auth.register(client)
    browse.register(client)

    logger.info("All handlers registered.")


# ── Main ─────────────────────────────────────────────────────────────

async def main() -> None:
    client = build_client()
    register_handlers(client)

    logger.info("TeleShell starting…")
    await client.start(bot_token=BOT_TOKEN)
    logger.info("TeleShell is live.  Listening for updates.")

    # Run until disconnected (Ctrl+C or kill).
    try:
        await client.run_until_disconnected()
    finally:
        await client.disconnect()
        logger.info("TeleShell shut down.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Interrupted.")
        sys.exit(0)
