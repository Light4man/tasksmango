# Task tracker

Telegram bot for tracking habits and tasks with PostgreSQL, Docker, reminders, statistics, and achievements.

## Quick start

1. Copy `.env.example` to `.env`.
2. Fill in `BOT_TOKEN`.
3. Run `docker compose up --build`.

## Local development

```bash
pip install -e .[dev]
pytest
```
