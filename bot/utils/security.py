"""Permission system.

Three tiers: AUTHORIZED < FULL_AUTH < OWNER.
Higher tiers implicitly include lower tiers.

Design note: The enum values are ordered so a simple ``>=`` comparison
answers "does user X have at least permission Y?".  Future commands
declare their required tier and the check is one line.
"""

from __future__ import annotations

import logging
from enum import IntEnum

from config import OWNER_ID, AUTHORIZED_USERS, FULL_AUTH_USERS

logger = logging.getLogger(__name__)


class Permission(IntEnum):
    """Permission levels, ordered by privilege."""
    NONE = 0
    AUTHORIZED = 1       # browse, download
    FULL_AUTH = 2        # reserved for privileged commands (phase 2+)
    OWNER = 3            # unrestricted


def get_permission(user_id: int) -> Permission:
    """Return the highest permission tier for *user_id*."""
    if user_id == OWNER_ID:
        return Permission.OWNER
    if user_id in FULL_AUTH_USERS:
        return Permission.FULL_AUTH
    if user_id in AUTHORIZED_USERS:
        return Permission.AUTHORIZED
    return Permission.NONE


def has_permission(user_id: int, required: Permission) -> bool:
    """Check whether *user_id* holds at least *required* permission."""
    return get_permission(user_id) >= required


def add_authorized(*user_ids: int) -> list[int]:
    """Add users to AUTHORIZED_USERS.  Returns IDs that were actually added."""
    added: list[int] = []
    for uid in user_ids:
        if uid == OWNER_ID or uid in AUTHORIZED_USERS:
            continue
        AUTHORIZED_USERS.add(uid)
        added.append(uid)
        logger.info("Authorized user added: %d", uid)
    return added


def add_full_auth(*user_ids: int) -> list[int]:
    """Add users to FULL_AUTH_USERS.  Returns IDs that were actually added."""
    added: list[int] = []
    for uid in user_ids:
        if uid == OWNER_ID or uid in FULL_AUTH_USERS:
            continue
        FULL_AUTH_USERS.add(uid)
        added.append(uid)
        logger.info("Full-auth user added: %d", uid)
    return added
