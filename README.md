# NDtech Spaza — small POS for spaza shops

A deliberately **small** Point-of-Sale app for a single spaza shop:

- **Products / stock** — add items with a name, price, category, and stock count.
  Get a warning when stock runs low.
- **POS / checkout** — tap products to build a cart, choose cash / card / mobile,
  and complete the sale. Stock is deducted automatically.
- **Sales history** — see every sale with its items and totals, and filter by day to
  get a daily total.
- **Dashboard** — today's takings, low-stock alerts, and recent sales at a glance.

That's all. One shop, one database (SQLite), server-rendered HTML — no separate
frontend build, no microservices.

## Run it locally

```bash
pip install -r requirements.txt
cp .env.example .env          # then set a real DJANGO_SECRET_KEY
python manage.py migrate
python manage.py createsuperuser   # optional, for the /admin area
python manage.py runserver
```

Open http://localhost:8000, create an account, and start adding stock.

### Required environment variables (`.env`)

| Variable | Description |
|----------|-------------|
| `DJANGO_SECRET_KEY` | Secret key. **Set a real value in production.** |
| `DJANGO_DEBUG` | `True` for local dev, `False` in production. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts (e.g. `localhost,127.0.0.1`). |

## Project layout

```
confige/        Django project settings & URLs (minimal)
nano/           The only app: models, views, URLs, templates
manage.py       Django entrypoint
requirements.txt
```

## Notes

- Data lives in `db.sqlite3` — back it up like any other file.
- To deploy, run the app with Gunicorn behind your host of choice. SQLite is fine
  for a single shop; switch `DATABASES` to PostgreSQL later if you ever need to.
