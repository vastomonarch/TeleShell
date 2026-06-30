# TeleShell

A Telegram bot that turns your VPS into a browsable filesystem.

Built with **Telethon** on Python 3.12+.

## Features (Phase 1)

- Browse any directory via inline buttons
- Download any file type directly into Telegram
- Per-user navigation state (concurrent browsing is safe)
- Three-tier permission model: Owner → Full-Auth → Authorized
- Paginated keyboards for large directories
- Path traversal protection and callback validation

## Install

```bash
# Clone or copy the bot/ directory
cd bot

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your BOT_TOKEN, OWNER_ID, API_ID, API_HASH, and initial user lists
# API_ID and API_HASH come from https://my.telegram.org
```

## Run

```bash
python main.py
```

First run will prompt you to authenticate with your Telegram account
if no session file exists.  Subsequent runs use the cached session.

## Commands

| Command | Who | Description |
|---------|-----|-------------|
| `/start` | Any authorized user | Welcome message + Browse button |
| `/help` | Any authorized user | Command reference |
| `ls` | Any authorized user | List current directory |
| `ls /path` | Any authorized user | Jump to and list a specific directory |
| `/auth <id> ...` | Owner only | Add users to authorized list |
| `/fullauth <id> ...` | Owner only | Add users to full-auth list |

## Project Structure

```
bot/
├── main.py              # Entry point
├── config.py            # .env loader and constants
├── handlers/
│   ├── start.py         # /start + Browse button
│   ├── help.py          # /help
│   ├── browse.py        # ls + filesystem browser callbacks
│   └── auth.py          # /auth, /fullauth
├── utils/
│   ├── filesystem.py    # Path operations, listing, MIME
│   └── security.py      # Permission model
├── .env                 # Your secrets (git-ignored)
├── .env.example         # Template
├── requirements.txt
└── README.md
```

## Adding New Commands

1. Create `handlers/your_command.py`
2. Define `register(client: TelegramClient)` in it
3. Import and call `your_command.register(client)` in `main.py`

That's it.

## License

MIT
