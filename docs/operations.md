# Operations

Start a local development instance with:

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_demo
docker compose exec web python manage.py generate_fixtures
```

Set `DEMO_ENABLED=1` and `DEMO_PASSWORD` only for local demo use.

## Production deployment

The production Compose overlay runs Gunicorn with Django debug and demo accounts disabled. It leaves the web container unpublished on the host and connects it to the existing `continuum_frontend-edge` Docker network for the shared Nginx proxy. Do not start it on a host without that proxy network.

Create a private env file from `.env.production.example`; generate unique `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD` values with a secret manager or `openssl rand -hex 48`, and set the trusted host/origin to the deployed HTTPS hostname. Then start the app:

```bash
docker compose -f compose.yaml -f compose.production.yaml --env-file .env.production up --build -d
docker compose -f compose.yaml -f compose.production.yaml --env-file .env.production ps
```

The proxy's HTTP site must serve `/.well-known/acme-challenge/` from the existing `continuum_acme-webroot` volume, redirect other HTTP requests to HTTPS, and use the matching certificate from `continuum_letsencrypt`. Add the HTTPS site only after that certificate exists. For Doces, the site files are in `deploy/nginx/`; the app upstream is `docsystem-web:8000`. Configure DNS to reach this server before requesting a certificate. Do not expose port 8000 directly or enable demo accounts on a public host.

The host's `chiko-certbot-renew.timer` renews certificates from the shared Let's Encrypt volume and reloads Nginx after renewal; keep it enabled. Create production role-bearing accounts explicitly (`createsuperuser`, then a matching `UserProfile` role); do not run `seed_demo`.

This Compose setup does not schedule backups. Back up PostgreSQL and the private PDF volume together, then rehearse restore in a clean environment before storing real invoices. Worker retries use 5 seconds then 30 seconds and stop after three claims.
