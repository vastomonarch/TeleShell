"""Configuration loader.

Reads .env and exposes typed constants. All permission lists are mutable
sets so handlers can add users at runtime without restarting.
"""

from __future__ import annotations

import os
import sys
import logging
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Load .env from the same directory as this file
# ---------------------------------------------------------------------------
_ENV_PATH = Path(__file__).resolve().parent / ".env"
if not _ENV_PATH.exists():
    logger.critical(".env file not found at %s", _ENV_PATH)
    sys.exit(1)

load_dotenv(_ENV_PATH)

# ---------------------------------------------------------------------------
# Required values – crash early if missing
# ---------------------------------------------------------------------------
BOT_TOKEN: str = os.environ["BOT_TOKEN"]
OWNER_ID: int = int(os.environ["OWNER_ID"])
API_ID: int = int(os.environ.get("API_ID", "0"))
API_HASH: str = os.environ.get("API_HASH", "")

# ---------------------------------------------------------------------------
# Permission lists – mutable at runtime
# ---------------------------------------------------------------------------

def _parse_id_set(key: str) -> set[int]:
    raw = os.getenv(key, "")
    return {int(uid.strip()) for uid in raw.split(",") if uid.strip()}

# Authorized users can browse and download.
AUTHORIZED_USERS: set[int] = _parse_id_set("AUTHORIZED_USERS")

# Full-auth users will get privileged commands in future phases.
FULL_AUTH_USERS: set[int] = _parse_id_set("FULL_AUTH_USERS")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
# Root directory the bot can access.  Defaults to "/" (full VPS access).
# Override with FS_ROOT env var if you want to sandbox browsing.
FS_ROOT: Path = Path(os.getenv("FS_ROOT", "/")).resolve()
