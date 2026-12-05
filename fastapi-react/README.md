# NetPulse FastAPI + React

This is the continuing Hands-on 1–7 and 9 workspace. It uses FastAPI, SQLAlchemy/SQLite, structured request logs, a React dashboard, device analytics, and role-based JWT access. The Django Hands-on 8 project is a separate sibling directory and does not share this database.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` locally. Set `JWT_SECRET_KEY` to a random value, for example `python -c "import secrets; print(secrets.token_urlsafe(48))"`, and set distinct `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD` values of at least 12 characters. Never commit `.env` or share these credentials.

```bash
python -m scripts.seed_users
python -m scripts.seed_devices
python -m scripts.seed_demo_alerts
python -m pytest -q
python -m uvicorn app.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL (normally `http://localhost:5173`). FastAPI Swagger is at `http://127.0.0.1:8000/docs`. Vite proxies `/api` to FastAPI. Demo login names are `admin` and `viewer`; passwords come only from the local `.env`.

## API and roles

`GET /health` and `POST /auth/login` are public. Authenticated users can read `/devices`, `/devices/summary`, `/devices/{device_id}`, `/devices/{device_id}/probe`, `/alerts`, and `/analytics/devices`. Admins alone can register devices and update status. Passwords are Argon2-hashed; JWTs are short-lived and held in browser memory only. A refresh requires signing in again.

The device list supports `search`, `status`, `device_type`, `limit`, and `offset`. Search checks name, ID, and IP. An online-to-offline transition writes exactly one alert in the same SQLite transaction. Analytics are read-only and use grouped counts, joins, and a latest-alert subquery. Each HTTP response includes a validated `X-Request-ID`; application logs are JSON, omit query strings and bodies, and redact exact sensitive keys.

`seed_demo_alerts` backs up the current SQLite file before adding four clearly marked `DEMO:` alerts. A second run skips duplicates. Remove only those marked records with `python -m scripts.seed_demo_alerts --remove`; the cleanup also creates a backup. Inspect query plans with `python -m scripts.explain_analytics`.

## Architecture notes

Routes translate HTTP input and access rules; `DeviceService` owns registration and transition rules; the `DeviceRepository` Protocol has SQLAlchemy and in-memory implementations; `events.py` records the offline transition event. `get_session()` owns commit/rollback for each request. The simulated asynchronous probe is deterministic and never contacts a real device. Its synchronous SQLite existence lookup inside an async route is a small-lab trade-off; production code should move the lookup to a sync route or a threadpool. This is not a production monitoring or identity platform; use HTTPS, managed secrets, rate limiting, and operational review before deployment.