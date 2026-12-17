# Habit Tracker API

A Flask backend that helps busy students track daily habits and stay consistent.

**Status:** register, login, profile, an admin-only route and full CRUD for habits (owner-only, paginated) are built. Completions are planned.

## Setup (macOS/Linux)

Requires Git and Python 3.10 or higher. If `python3 --version` is older,
use a newer command such as `python3.12` to create the environment.

```bash
git clone https://github.com/dalliscampbell/backend-project.git
cd backend-project
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

In `.env`, replace the `JWT_SECRET` placeholder with the output of:

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

## Run

```bash
flask --app habits_app run --debug --port 5001
```

Open http://127.0.0.1:5001/health. You should see `"status": "ok"`.

## Run with Docker Compose

This starts the API and a Postgres database with one command.

### Prerequisites

- Docker Desktop (or Docker Engine with the Compose plugin). Check with `docker compose version`.
- Port 8000 free on your machine.

### 1. Get the code

```bash
git clone https://github.com/dalliscampbell/backend-project.git
cd backend-project
git checkout unit-10-postgres
```

The Compose setup lives on `unit-10-postgres` until it is merged into `main`.

### 2. Create your `.env`

```bash
cp .env.example .env
```

Open `.env` and set:

- `JWT_SECRET`: a long random string. Generate one with `openssl rand -hex 32`. Do not leave the placeholder.
- `POSTGRES_PASSWORD`: generate one with `openssl rand -hex 16`. Use only letters and digits, because it is placed inside a database URL.
- `POSTGRES_USER` and `POSTGRES_DB`: the defaults (`habits`) are fine.

Never commit `.env`. It is listed in `.gitignore`.

### 3. Start the app and the database

```bash
docker compose up -d --build
docker compose ps
```

`db` should show `healthy` and `app` should show `Up`. The first build takes a minute or two.

### 4. Create the tables

```bash
docker compose run --rm app flask --app habits_app db upgrade
```

Run this once after the first start, and again whenever you pull new migrations.

### 5. Check that it works

```bash
curl -i http://localhost:8000/health
curl -i -X POST http://localhost:8000/register -H "Content-Type: application/json" -d '{"email":"you@example.com","password":"a-long-password-1"}'
curl -i -X POST http://localhost:8000/login -H "Content-Type: application/json" -d '{"email":"you@example.com","password":"a-long-password-1"}'
```

Expect `200` with `{"status":"ok"}`, then `201`, then `200` with a `token`. To call a protected route, send the token:

```bash
curl -i http://localhost:8000/habits -H "Authorization: Bearer <paste the token here>"
```

### 6. Check that data persists

```bash
docker compose down
docker compose up -d
```

Log in again with the same email and password. It should still return `200`, because the data lives in the `pgdata` volume, not the container.

### Stopping and cleaning up

- `docker compose down` stops everything and keeps your data.
- `docker compose down -v` also deletes the database volume and all its data.
- `docker compose logs app` shows the app's logs if something fails.
