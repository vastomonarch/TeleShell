"""Filesystem helpers.

Thin wrappers around pathlib that the browse handler calls.
Keeps I/O and path logic in one place so handlers stay declarative.
"""

from __future__ import annotations

import logging
import mimetypes
from pathlib import Path

logger = logging.getLogger(__name__)

# Maximum file size Telethon will upload without complaint (2 GB).
MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024


def list_directory(path: Path) -> list[Path]:
    """Return sorted entries: directories first, then files, alphabetical."""
    try:
        entries = sorted(
            path.iterdir(),
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
    except PermissionError:
        logger.warning("Permission denied listing %s", path)
        return []
    except FileNotFoundError:
        logger.warning("Directory vanished: %s", path)
        return []
    return entries


def safe_resolve(path: Path) -> Path | None:
    """Resolve symlinks and return the absolute path, or None on error."""
    try:
        return path.resolve()
    except (OSError, ValueError):
        return None


def file_size_mb(path: Path) -> float:
    """Return file size in megabytes."""
    try:
        return path.stat().st_size / (1024 * 1024)
    except OSError:
        return 0.0


def mime_for(path: Path) -> str | None:
    """Best-guess MIME type for a file, or None."""
    mime, _ = mimetypes.guess_type(str(path))
    return mime
