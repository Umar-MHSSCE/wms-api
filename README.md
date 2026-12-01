# Warehouse Management System: API

Django REST Framework backend for the warehouse take-home. The React UI lives in the UI repository (see its README for the hosted links, `DESIGN.md` and the Playwright tests).

- Python **3.13** (developed and tested on 3.13)
- Django 6.1, Django REST Framework, SimpleJWT (token login), django-cors-headers
- Database: **SQLite locally**, **Postgres when hosted** (see "Local vs hosted")

## Local setup

```bash
python -m venv venv
source venv/bin/activate            # Windows (Git Bash): source venv/Scripts/activate
pip install -r requirements.txt

# Demo account passwords: pick your own disposable values, 12-128 characters, no spaces.
export EVAL_ADMIN_PASSWORD=...
export EVAL_AUDITOR_PASSWORD=...
export EVAL_TECHNICIAN_PASSWORD=...
# Optional: EVAL_ADMIN_USERNAME / EVAL_AUDITOR_USERNAME / EVAL_TECHNICIAN_USERNAME
# (defaults: demo_admin, demo_auditor, demo_technician)

export SQLITE_PATH=db.sqlite3       # optional, this is the default
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

`.env.example` lists every variable with placeholders. The server does not read `.env` itself; export the variables in your shell.

### What `seed_demo` does

Safe to run repeatedly (it never deletes anything):

- creates or updates the three demo users from the `EVAL_*` variables (new password, role and active flag are re-applied)
- creates the 25 locations (A1 is the transfer point) and one shuttle (`SHUTTLE-01`, idle, 87%)
- adds three sample pallets (B2, C3, E5) only if those pallets and slots are not already in use
- writes seven days of sample occupancy history and today's snapshot

Re-running does not touch other users, pallets or history rows, apart from refreshing the sample history values.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `SQLITE_PATH` | SQLite file path (local) | `db.sqlite3` |
| `DATABASE_URL` | Postgres URL. If set, it replaces SQLite | unset |
| `EVAL_{ADMIN,AUDITOR,TECHNICIAN}_USERNAME` | Demo usernames | `demo_*` |
| `EVAL_{ADMIN,AUDITOR,TECHNICIAN}_PASSWORD` | Demo passwords (required by `seed_demo`) | none |
| `DJANGO_ALLOWED_HOSTS` | Comma separated hosts | `127.0.0.1,localhost` |
| `CORS_ALLOWED_ORIGINS` | Comma separated UI origins | `http://localhost:5173` |
| `DJANGO_SECRET_KEY` | Signing key. Required when hosted | dev-only key |
| `DJANGO_DEBUG` | `1` turns debug on | off |

`evaluation.json` runs `seed_demo` after migrations and uses `/health/` (no login needed) as the readiness check.

## API summary

| Method and path | Who |
| --- | --- |
| `GET /health/` | anyone |
| `POST /api/auth/login/`, `POST /api/auth/refresh/` | anyone (JWT) |
| `GET /api/me/`, `GET /api/locations/`, `GET /api/shuttle/` | any signed-in user |
| `POST /api/pallets/load/`, `POST /api/locations/<code>/unload/` | technician, admin |
| `GET /api/dashboard/` | auditor, admin |
| `/api/users/` (list, create, patch, delete) | admin |

Roles are enforced here on the server (`warehouse/permissions.py`), not just hidden in the UI. Business rules and decisions are explained in `DESIGN.md` in the UI repository.

## Local vs hosted

| | Local | Hosted |
| --- | --- | --- |
| Database | SQLite file | Postgres through `DATABASE_URL` |
| Server | `runserver` | `gunicorn config.wsgi` |
| Static files | not needed | `collectstatic` + WhiteNoise (Django admin only) |
| Debug | off | off |

Free hosting sleeps when idle, so the first request after a pause can take about a minute.
The load and unload paths rely on database constraints (unique slot, pallet number and barcode) plus transactions, so two simultaneous requests cannot double-book a slot on either database.

## Tests

The end-to-end Playwright suite is in the UI repository and exercises this API through the real UI. `warehouse/tests.py` is intentionally empty.