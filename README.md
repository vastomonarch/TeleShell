# TeleShell

A Telegram bot that turns your Linux VPS into a browsable filesystem — built with **Telethon** on Python 3.12+.

Browse directories, navigate with inline buttons, and download any file directly into Telegram. Access is owner-controlled with a three-tier permission model.

> **Phase 1** — Filesystem browsing and file downloading only.
> Terminal, editors, uploads, process management, and more are planned for future phases.

---

## Features

- **Inline filesystem browser** — navigate directories via button clicks, no commands needed
- **File downloads** — tap any file to upload it directly into the chat
- **Live progress dashboard** — terminal-style box with spinner, speed, ETA, and progress bar during uploads
- **Per-user state** — each user maintains their own working directory simultaneously
- **Pagination** — large directories split across pages automatically
- **Three-tier permissions** — Owner → Full Auth → Authorized
- **Path traversal protection** — callback data validated, no crafted paths escape the sandbox
- **Configurable root** — set `FS_ROOT` to sandbox browsing to a subtree

---

## Architecture

```
TeleShell/
├── bot/
│   ├── main.py              # Entry point, client setup, handler registration
│   ├── config.py            # .env loader, typed constants
│   ├── handlers/
│   │   ├── start.py         # /start command + Browse Files button
│   │   ├── help.py          # /help command
│   │   ├── browse.py        # ls command, filesystem browser, upload handler
│   │   └── auth.py          # /auth and /fullauth commands (owner only)
│   ├── utils/
│   │   ├── filesystem.py    # Directory listing, path resolution, file info
│   │   ├── security.py      # Permission enum, auth checks, runtime user management
│   │   └── progress.py      # Box-drawing dashboard, progress bar, formatters
│   ├── .env                 # Secrets (git-ignored)
│   ├── .env.example         # Template
│   └── requirements.txt
├── .gitignore
└── README.md
```

**Adding a new command:**

1. Create `handlers/your_command.py`
2. Define `register(client: TelegramClient)` in it
3. Import and call `your_command.register(client)` in `main.py`

---

## Installation

```bash
git clone https://github.com/vastomonarch/TeleShell.git
cd TeleShell/bot

python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

---

## Configuration

Copy the example and fill in your values:

```bash
cp .env.example .env
```

| Variable | Required | Description |
|----------|----------|-------------|
| `BOT_TOKEN` | Yes | Bot token from [@BotFather](https://t.me/BotFather) |
| `OWNER_ID` | Yes | Your Telegram user ID (single integer) |
| `API_ID` | Yes | From [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | Yes | From [my.telegram.org](https://my.telegram.org) |
| `AUTHORIZED_USERS` | No | Comma-separated user IDs with browse access |
| `FULL_AUTH_USERS` | No | Comma-separated user IDs with privileged access |
| `FS_ROOT` | No | Root directory for browsing (default: `/`) |

---

## Running

```bash
python main.py
```

---

## Commands

| Command | Who | Description |
|---------|-----|-------------|
| `/start` | Authorized+ | Welcome message with Browse Files button |
| `/help` | Authorized+ | List all available commands |
| `ls` | Authorized+ | List current directory (opens inline browser) |
| `ls /path` | Authorized+ | Jump to and list a specific directory |
| `/auth <id> ...` | Owner | Authorize users for browsing |
| `/fullauth <id> ...` | Owner | Grant full authorization (future privileged commands) |

**Unauthorized users** receive a rejection message and cannot interact further.

---

## Permission Model

| Level | Capabilities |
|-------|-------------|
| **Owner** | Everything — browse, download, authorize users, all future commands |
| **Full Auth** | Browse + download + future privileged commands |
| **Authorized** | Browse directories, list files, download files |
| **None** | Rejected on `/start`, all future commands silently ignored |

Permissions are checked via `utils.security.has_permission(user_id, Permission.LEVEL)` — new commands declare their required tier in one line.

---

## License

MIT
