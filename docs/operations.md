# Operations

Start locally with:

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py generate_fixtures
```

Set `DEMO_ENABLED=1` and `DEMO_PASSWORD` only for local demo use. Back up PostgreSQL and the private PDF volume together, then rehearse restore in a clean environment. Worker retries use 5 seconds then 30 seconds and stop after three claims.
