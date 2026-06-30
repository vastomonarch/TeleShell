"""Progress bar rendering for Telegram uploads.

Terminal-style box dashboard using Unicode block characters and box-drawing.
Renders to HTML <pre> blocks for monospace display in Telegram.

Heavily inspired by the progressbar_demo/ui/ module.
"""

from __future__ import annotations

import html
import time
from unicodedata import east_asian_width


# ── Display width (handles double-width emojis) ─────────────────────

def _display_width(text: str) -> int:
    """Return the display width of *text* in a monospace terminal.

    CJK and fullwidth chars count as 2, everything else as 1.
    Good enough — avoids the wcwidth dependency.
    """
    w = 0
    for ch in text:
        eaw = east_asian_width(ch)
        w += 2 if eaw in ("W", "F") else 1
    return w


def _truncate(text: str, width: int) -> str:
    """Truncate *text* to fit within *width* display columns."""
    cur = 0
    out: list[str] = []
    for ch in text:
        cw = 2 if east_asian_width(ch) in ("W", "F") else 1
        if cur + cw > width:
            break
        out.append(ch)
        cur += cw
    return "".join(out)


# ── Box Drawing ──────────────────────────────────────────────────────

_TL, _TR = "╭", "╮"
_BL, _BR = "╰", "╯"
_H, _V = "─", "│"
_LT, _RT = "├", "┤"

BOX_WIDTH = 30  # inner width (excluding borders)

# ── Eighth-Block Characters ──────────────────────────────────────────

BLOCKS = [" ", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█"]

# ── Spinner ──────────────────────────────────────────────────────────

SPINNER = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]


class Spinner:
    """Rotating braille spinner."""

    def __init__(self) -> None:
        self._i = 0

    def next(self) -> str:
        frame = SPINNER[self._i % len(SPINNER)]
        self._i += 1
        return frame


# ── Formatters ───────────────────────────────────────────────────────

_SIZE_UNITS = ["B", "KB", "MB", "GB", "TB"]
_SPEED_UNITS = ["B/s", "KB/s", "MB/s", "GB/s"]


def format_size(size_bytes: float) -> str:
    if size_bytes < 0:
        size_bytes = 0.0
    idx = 0
    size = float(size_bytes)
    while size >= 1024.0 and idx < len(_SIZE_UNITS) - 1:
        size /= 1024.0
        idx += 1
    unit = _SIZE_UNITS[idx]
    if size >= 100:
        return f"{size:.0f} {unit}"
    if size >= 10:
        return f"{size:.1f} {unit}"
    return f"{size:.2f} {unit}"


def format_speed(speed_bps: float) -> str:
    if speed_bps < 0:
        speed_bps = 0.0
    idx = 0
    speed = float(speed_bps)
    while speed >= 1024.0 and idx < len(_SPEED_UNITS) - 1:
        speed /= 1024.0
        idx += 1
    unit = _SPEED_UNITS[idx]
    if speed >= 100:
        return f"{speed:.0f} {unit}"
    if speed >= 10:
        return f"{speed:.1f} {unit}"
    return f"{speed:.2f} {unit}"


def format_time(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds} s"
    m, s = divmod(seconds, 60)
    return f"{m}m {s:02d}s"


def format_percent(percent: float) -> str:
    return f"{max(0.0, min(100.0, percent)):.1f}%"


# ── Progress Bar ─────────────────────────────────────────────────────

def progress_bar(percent: float, width: int = 20) -> str:
    """Eighth-block precision progress bar.

    Returns exactly *width* display columns: ``████▏           ``
    """
    clamped = max(0.0, min(100.0, percent))
    total_eighths = int((clamped / 100.0) * width * 8)
    full = total_eighths // 8
    rem = total_eighths % 8

    parts: list[str] = []
    for i in range(width):
        if i < full:
            parts.append(BLOCKS[8])       # █
        elif i == full and rem > 0:
            parts.append(BLOCKS[rem])
        else:
            parts.append(BLOCKS[0])       # ' '
    return "".join(parts)


# ── Box Helpers ──────────────────────────────────────────────────────

def _box_top(w: int) -> str:
    return f"{_TL}{_H * w}{_TR}"


def _box_bottom(w: int) -> str:
    return f"{_BL}{_H * w}{_BR}"


def _box_sep(w: int) -> str:
    return f"{_LT}{_H * w}{_RT}"


def _box_line(content: str, w: int) -> str:
    """Content inside ``│`` walls, padded to exactly *w* display columns."""
    text = _truncate(content, w)
    pad = w - _display_width(text)
    return f"{_V} {text}{' ' * max(0, pad)}"


# ── Dashboard Rendering ──────────────────────────────────────────────

def render_upload_dashboard(
    *,
    spinner: Spinner,
    filename: str,
    percent: float,
    transferred: float,
    total: float,
    speed: float,
    eta: float,
    elapsed: float,
    w: int = BOX_WIDTH,
) -> str:
    """Render the live upload progress dashboard as HTML <pre>."""
    bar = progress_bar(percent, width=20)
    pct = format_percent(percent)

    lines = [
        _box_top(w),
        _box_line(f"{spinner.next()} ⬆ Uploading", w),
        _box_line(f"📄 {filename}", w),
        _box_sep(w),
        _box_line(f"{bar}  {pct}", w),
        _box_line("", w),
        _box_line(f"📦  {format_size(transferred)} / {format_size(total)}", w),
        _box_line(f"⚡  {format_speed(speed)}", w),
        _box_line(f"⏳  ETA      {format_time(eta)}", w),
        _box_line(f"🕒  Elapsed  {format_time(elapsed)}", w),
        _box_bottom(w),
    ]

    return f"<pre>{html.escape(chr(10).join(lines), quote=False)}</pre>"


def render_upload_done(
    *,
    filename: str,
    total: float,
    elapsed: float,
    avg_speed: float,
    w: int = BOX_WIDTH,
) -> str:
    """Render the upload-complete dashboard as HTML <pre>."""
    bar = progress_bar(100.0, width=20)

    lines = [
        _box_top(w),
        _box_line("✅ Uploaded", w),
        _box_line(f"📄 {filename}", w),
        _box_sep(w),
        _box_line(bar, w),
        _box_line("", w),
        _box_line(f"📦  {format_size(total)}", w),
        _box_line(f"⚡  {format_speed(avg_speed)} avg", w),
        _box_line(f"🕒  Completed in {format_time(elapsed)}", w),
        _box_bottom(w),
    ]

    return f"<pre>{html.escape(chr(10).join(lines), quote=False)}</pre>"


def render_upload_error(
    *,
    filename: str,
    error: str,
    w: int = BOX_WIDTH,
) -> str:
    """Render an upload-error dashboard as HTML <pre>."""
    lines = [
        _box_top(w),
        _box_line("❌ Upload Failed", w),
        _box_line(f"📄 {filename}", w),
        _box_sep(w),
        _box_line(error[:w], w),
        _box_bottom(w),
    ]

    return f"<pre>{html.escape(chr(10).join(lines), quote=False)}</pre>"


# ── Upload Timer Helper ──────────────────────────────────────────────

class UploadTimer:
    """Tracks upload progress for the progress callback.

    Throttles message edits to avoid Telegram rate limits.
    """

    def __init__(
        self,
        total: float,
        edit_interval: float = 0.8,
        pct_threshold: float = 2.0,
    ) -> None:
        self.total = total
        self.t0 = time.monotonic()
        self.last_edit = 0.0
        self.last_pct = -1.0
        self.edit_interval = edit_interval
        self.pct_threshold = pct_threshold

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    def should_edit(self, current: int) -> bool:
        """Return True if enough time or progress has passed to justify an edit."""
        if self.total <= 0:
            return False
        pct = current / self.total * 100
        now = time.monotonic()
        if (now - self.last_edit) >= self.edit_interval or abs(pct - self.last_pct) >= self.pct_threshold:
            self.last_edit = now
            self.last_pct = pct
            return True
        return False

    def speed(self) -> float:
        """Current average speed in bytes/sec."""
        e = self.elapsed
        return self.total / e if e > 0 else 0.0

    def eta(self, current: int) -> float:
        """Estimated seconds remaining."""
        if self.total <= 0:
            return 0.0
        remaining = self.total - current
        spd = self.speed()
        return remaining / spd if spd > 0 else 0.0
