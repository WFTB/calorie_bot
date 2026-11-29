# Telegram bot for weight and nutrition tracking

Asynchronous Telegram bot based on aiogram 3, PostgreSQL and SQLAlchemy 2.
The bot tracks profile data, weight, nutrition, water, training, body measurements,
goals and account exports.

## Requirements

- Python 3.12+
- PostgreSQL 14+
- Telegram Bot API token

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `.env`. Do not commit this file or Telegram/database secrets.

Required settings:

- `BOT_TOKEN`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`

Optional:

- `DB_ECHO=false`

Create and migrate the database:

```bash
python scripts/check_db.py
alembic upgrade head
python main.py
```

## Docker Compose

Set `DB_PASSWORD` and `BOT_TOKEN` in `.env`, then run:

```bash
docker compose up -d --build
docker compose logs -f bot
```

The bot container applies Alembic migrations before starting.

## systemd

Copy the project to `/opt/calorie_bot`, create a dedicated `calorie-bot`
system account and install:

```bash
sudo cp calorie-bot.service /etc/systemd/system/calorie-bot.service
sudo systemctl daemon-reload
sudo systemctl enable --now calorie-bot
sudo systemctl status calorie-bot
```

## Database migrations

```bash
alembic upgrade head
alembic current
alembic check
```

Create a migration after model changes:

```bash
alembic revision --autogenerate -m "describe change"
```

## Backups

Create a PostgreSQL dump:

```bash
source .venv/bin/activate
set -a
source .env
set +a
./scripts/backup_postgres.sh
```

Restore a dump:

```bash
./scripts/restore_postgres.sh ./backups/calorie_bot_TIMESTAMP.dump
```

Verify an archive before restoration:

```bash
./scripts/verify_backup.sh ./backups/calorie_bot_TIMESTAMP.dump
```

Test restore into a separate database before production recovery.

## Main sections

- weight measurements and history;
- manual nutrition diary and daily macro totals;
- water tracking and personal target;
- training journal;
- body measurements and parameterized SVG model;
- profile and calculation of BMR/TDEE/calorie and macro targets;
- goals and progress summary;
- CSV, Excel and PDF weight exports;
- confirmed account deletion.
- product search and user-defined products;
- recipes and reusable meal templates;
- copying the previous nutrition day;
- exercise sets, repetitions and working weight;
- period weight, nutrition and activity analytics;
- achievements and personal records.

## Safety

Calculations are informational and not a medical diagnosis. Data access is
scoped by Telegram user and SQLAlchemy ownership filters. Reminders respect
user time zones. Secrets must remain in `.env` or the server environment.

## Testing

```bash
python -m compileall main.py bot database
python -m pytest -q
alembic check
```
