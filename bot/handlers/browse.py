"""Filesystem browser — the core of TeleShell.

Provides:
  • /ls command
  • Inline-keyboard navigation (directories, parent, pagination)
  • File upload on button press with demo2-style progress dashboard

State lives in module-level dicts keyed by user_id.  Each user gets an
independent BrowseState so concurrent browsing never interferes.

Callback data encoding (all < 64 bytes):
  nav:<idx>   — enter directory at *idx* in the cached listing
  dl:<idx>    — download file at *idx*
  up          — parent directory
  pg:<num>    — jump to page *num*
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from pathlib import Path

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.tl.types import KeyboardButtonCallback

from config import FS_ROOT
from utils.security import Permission, get_permission
from utils.filesystem import list_directory, safe_resolve, file_size_mb
from utils.progress import (
    Spinner,
    UploadTimer,
    format_size,
    render_upload_dashboard,
    render_upload_done,
    render_upload_error,
)

logger = logging.getLogger(__name__)

ITEMS_PER_PAGE = 20


# ── Per-user browsing state ──────────────────────────────────────────────

@dataclass
class BrowseState:
    cwd: Path
    entries: list[Path] = field(default_factory=list)
    page: int = 0


# user_id → BrowseState
_states: dict[int, BrowseState] = {}


def _get_state(user_id: int) -> BrowseState:
    """Return existing state or create one rooted at FS_ROOT."""
    if user_id not in _states:
        _states[user_id] = BrowseState(cwd=FS_ROOT)
    return _states[user_id]


# ── Keyboard builder ─────────────────────────────────────────────────────

def _build_keyboard(state: BrowseState) -> list[list[KeyboardButtonCallback]]:
    """Build an inline keyboard for the current page of *state*."""
    entries = state.entries
    total = len(entries)
    page = state.page
    start = page * ITEMS_PER_PAGE
    end = min(start + ITEMS_PER_PAGE, total)
    page_entries = entries[start:end]

    keyboard: list[list[KeyboardButtonCallback]] = []

    # Parent directory button (skip if already at root)
    if state.cwd != state.cwd.parent:
        keyboard.append([KeyboardButtonCallback(
            "⬅ Parent Directory",
            data=b"up",
        )])

    # Directory and file entries
    for i, entry in enumerate(page_entries, start=start):
        if entry.is_dir():
            label = f"📁 {entry.name}"
            data = f"nav:{i}".encode()
        else:
            label = f"📄 {entry.name}"
            data = f"dl:{i}".encode()
        keyboard.append([KeyboardButtonCallback(label, data=data)])

    # Pagination row
    pagination: list[KeyboardButtonCallback] = []
    if start > 0:
        pagination.append(KeyboardButtonCallback(
            "◀ Previous",
            data=f"pg:{page - 1}".encode(),
        ))
    if end < total:
        pagination.append(KeyboardButtonCallback(
            "▶ Next",
            data=f"pg:{page + 1}".encode(),
        ))
    if pagination:
        keyboard.append(pagination)

    return keyboard


def _header_text(cwd: Path, total: int, page: int) -> str:
    """Render the path header shown above the keyboard."""
    pages = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    text = f"**Current Path**\n`{cwd}`\n\n"
    if total == 0:
        text += "_Empty directory._"
    else:
        text += f"{total} items"
        if pages > 1:
            text += f"  ·  page {page + 1}/{pages}"
    return text


def _safe_buttons(keyboard: list) -> list | None:
    """Return keyboard if non-empty, else None (Telegram rejects [])."""
    return keyboard if keyboard else None


# ── Public entry point used by /start button and /ls ─────────────────────

async def open_browse(
    event: events.CallbackQuery.Event | events.NewMessage.Event,
    user_id: int,
) -> None:
    """Initialise or reset browse state and show the keyboard."""
    state = _get_state(user_id)
    state.entries = list_directory(state.cwd)
    state.page = 0

    text = _header_text(state.cwd, len(state.entries), 0)
    keyboard = _build_keyboard(state)

    btns = _safe_buttons(keyboard)
    if isinstance(event, events.CallbackQuery.Event):
        await event.edit(text, buttons=btns)
    else:
        await event.reply(text, buttons=btns)

    logger.info("Browse opened: user=%d cwd=%s items=%d", user_id, state.cwd, len(state.entries))


# ── Navigation helpers ───────────────────────────────────────────────────

async def _navigate_to(
    event: events.CallbackQuery.Event, user_id: int, target: Path,
) -> None:
    """Update state to *target* directory and redraw."""
    resolved = safe_resolve(target)
    if resolved is None or not resolved.is_dir():
        await event.answer("Directory not accessible.", alert=True)
        return

    state = _get_state(user_id)
    state.cwd = resolved
    state.entries = list_directory(resolved)
    state.page = 0

    text = _header_text(resolved, len(state.entries), 0)
    keyboard = _build_keyboard(state)
    await event.edit(text, buttons=_safe_buttons(keyboard))


async def _paginate(
    event: events.CallbackQuery.Event, user_id: int, page: int,
) -> None:
    """Redraw the keyboard at a different page."""
    state = _get_state(user_id)
    total = len(state.entries)
    max_page = max(0, (total - 1) // ITEMS_PER_PAGE)

    if page < 0 or page > max_page:
        await event.answer("No more items.")
        return

    state.page = page
    text = _header_text(state.cwd, total, page)
    keyboard = _build_keyboard(state)
    await event.edit(text, buttons=_safe_buttons(keyboard))


# ── File upload with demo2-style progress dashboard ──────────────────────

async def _download_file(
    event: events.CallbackQuery.Event, entry: Path,
) -> None:
    """Upload a file to Telegram with a live progress dashboard."""
    total = entry.stat().st_size
    logger.info("Upload requested: %s (%s)", entry, format_size(total))

    await event.answer(f"Uploading {entry.name}…")

    spinner = Spinner()
    timer = UploadTimer(total)

    # Initial 0% dashboard
    dashboard = render_upload_dashboard(
        spinner=spinner, filename=entry.name,
        percent=0.0, transferred=0.0, total=total,
        speed=0.0, eta=0.0, elapsed=0.0,
    )
    progress_msg = await event.client.send_message(
        event.chat_id, dashboard, parse_mode="html",
    )

    async def _on_progress(current: int, t: int) -> None:
        nonlocal total
        if t > 0:
            total = t
        if not timer.should_edit(current):
            return
        text = render_upload_dashboard(
            spinner=spinner, filename=entry.name,
            percent=current / total * 100 if total else 0,
            transferred=current, total=total,
            speed=timer.speed(), eta=timer.eta(current),
            elapsed=timer.elapsed,
        )
        try:
            await progress_msg.edit(text, parse_mode="html")
        except FloodWaitError as e:
            await asyncio.sleep(e.seconds + 1)
        except Exception:
            pass  # deleted or other — skip

    try:
        await event.client.send_file(
            event.chat_id,
            file=str(entry),
            force_document=True,
            progress_callback=_on_progress,
        )

        # Done screen
        done = render_upload_done(
            filename=entry.name, total=total,
            elapsed=timer.elapsed,
            avg_speed=total / timer.elapsed if timer.elapsed > 0 else 0,
        )
        try:
            await progress_msg.edit(done, parse_mode="html")
        except FloodWaitError:
            pass  # rate-limited — file already uploaded, just skip the done screen
        logger.info("Upload complete: %s (%.1fs)", entry, timer.elapsed)

    except FileNotFoundError:
        try:
            err = render_upload_error(filename=entry.name, error="File no longer exists.")
            await progress_msg.edit(err, parse_mode="html")
        except FloodWaitError:
            pass
    except PermissionError:
        try:
            err = render_upload_error(filename=entry.name, error="Permission denied.")
            await progress_msg.edit(err, parse_mode="html")
        except FloodWaitError:
            pass
    except Exception as exc:
        logger.exception("Upload failed for %s", entry)
        try:
            err = render_upload_error(filename=entry.name, error=str(exc)[:200])
            await progress_msg.edit(err, parse_mode="html")
        except FloodWaitError:
            pass


# ── Handler registration ─────────────────────────────────────────────────

def register(client: TelegramClient) -> None:

    # ---- /ls command ----
    @client.on(events.NewMessage(pattern=r"ls(?:@\S+)?(?:\s+(.*))?$"))
    async def _ls(event: events.NewMessage.Event) -> None:
        uid = event.sender_id
        if get_permission(uid) == Permission.NONE:
            return

        state = _get_state(uid)

        # Optional argument: absolute path to jump to.
        # e.g.  ls /var/log
        match = event.pattern_match
        target_str = match.group(1) if match and match.group(1) else None

        if target_str:
            target = safe_resolve(Path(target_str))
            if target is None or not target.is_dir():
                await event.reply(f"Not a directory: `{target_str}`")
                return
            state.cwd = target

        state.entries = list_directory(state.cwd)
        state.page = 0

        text = _header_text(state.cwd, len(state.entries), 0)
        keyboard = _build_keyboard(state)
        await event.reply(text, buttons=_safe_buttons(keyboard))

        logger.info("ls from user=%d cwd=%s items=%d", uid, state.cwd, len(state.entries))

    # ---- Callback query router ----
    @client.on(events.CallbackQuery)
    async def _callback(event: events.CallbackQuery.Event) -> None:
        uid = event.sender_id
        data = event.data  # bytes

        # Reject unauthorized users entirely.
        if get_permission(uid) == Permission.NONE:
            await event.answer("Access denied.", alert=True)
            return

        # Dispatch based on prefix.
        try:
            if data == b"up":
                state = _get_state(uid)
                parent = state.cwd.parent
                if parent == state.cwd or not parent.is_relative_to(FS_ROOT):
                    await event.answer("Already at root.")
                    return
                await _navigate_to(event, uid, parent)

            elif data.startswith(b"nav:"):
                idx = int(data.split(b":")[1])
                state = _get_state(uid)
                if idx < 0 or idx >= len(state.entries):
                    await event.answer("Stale entry. Refreshing…")
                    state.entries = list_directory(state.cwd)
                    state.page = 0
                    kb = _build_keyboard(state)
                    await event.edit(
                        _header_text(state.cwd, len(state.entries), 0),
                        buttons=_safe_buttons(kb),
                    )
                    return

                entry = state.entries[idx]
                if not entry.is_dir():
                    await event.answer("Not a directory.")
                    return
                await _navigate_to(event, uid, entry)

            elif data.startswith(b"dl:"):
                idx = int(data.split(b":")[1])
                state = _get_state(uid)
                if idx < 0 or idx >= len(state.entries):
                    await event.answer("Stale entry. Refreshing…")
                    return

                entry = state.entries[idx]
                if entry.is_dir():
                    await event.answer("This is a directory.")
                    return
                await _download_file(event, entry)

            elif data.startswith(b"pg:"):
                page = int(data.split(b":")[1])
                await _paginate(event, uid, page)

            else:
                await event.answer("Unknown action.")

        except (ValueError, IndexError) as exc:
            logger.warning("Malformed callback from user %d: %s — %s", uid, data, exc)
            await event.answer("Invalid action.", alert=True)
