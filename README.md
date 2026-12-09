# Habit Tracker API

A Flask backend that helps busy students track daily habits and stay consistent.

**Status:** project setup only. The only endpoint so far is `GET /health`.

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
