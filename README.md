# email-spy

Backend API for an email intelligence and funnel-tracking SaaS. It ingests emails from a Gmail inbox, takes screenshots of HTML email bodies, and stores them alongside structured marketing funnel data (brands, campaigns, pages). Users can browse and unlock campaigns using a credit system backed by Stripe payments.

## Tech stack

- Python 3.11, Django 5, Django REST Framework
- PostgreSQL, Redis, Celery
- Azure Blob Storage (media files)
- Stripe (payments), Gmail API (email ingestion), Selenium/headless Chrome (screenshots)

## Running locally

Requires Docker and Docker Compose.

```bash
cp .env.example .env   # fill in required values
docker build -t email-spy-backend .
docker compose up
```

The server starts at `http://localhost:8000`. Migrations run automatically on startup.

**Required environment variables:**

| Variable | Description |
|---|---|
| `secret_key` | Django secret key |
| `DATABASE_NAME` / `DATABASE_USER` / `DATABASE_PASSWORD` / `DATABASE_HOST` | PostgreSQL connection |
| `CELERY_BROKER_URL` | Redis URL (default: `redis://:123@redis:6379/2`) |
| `AZURE_ACCOUNT_NAME` / `AZURE_ACCOUNT_KEY` / `AZURE_ACCOUNT_CONTAINER` | Azure Blob Storage |
| `GMAIL_API_TOKEN` | Base64-encoded Gmail OAuth2 token JSON |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google OAuth2 login |
| `STRIPE_SECRET_KEY` / `STRIPE_PUBLIC_KEY` | Stripe API keys |
| `STRIPE_SUCCESS_URL` / `STRIPE_CANCEL_URL` | Stripe redirect URLs |

## API

Base path: `/api/v1/`

| Prefix | Description |
|---|---|
| `auth/` | Registration, login, JWT refresh, password reset |
| `auth/google/` | Google OAuth2 login |
| `campaigns/` | Browse and unlock marketing campaigns/funnels |
| `tags/` | Campaign tags |
| `stripe/` | Stripe checkout and webhook |
| `docs/swagger/` | Swagger UI |
| `internal/admin/` | Django admin |

Authentication uses JWT stored in httponly cookies (`_auth` / `_refresh`). Access tokens expire after 1 hour; refresh tokens after 1 day.

## Background tasks

The `email_spy` Celery task runs nightly (midnight UTC). It:
1. Authenticates with Gmail using the configured OAuth2 token
2. Fetches all messages and stores them in the database
3. Renders HTML email bodies to screenshots via headless Chrome
4. Uploads screenshots to Azure Blob Storage

Start the worker and scheduler alongside the server:

```bash
celery --app config:celery_app worker --loglevel=INFO
celery -A config:celery_app beat -l info -s /tmp/celery-beat
```

## Campaign data ingestion

Staff users can upload campaigns as ZIP files via `POST /api/v1/campaigns/upload-campaign/`. The ZIP must contain one or more subdirectories, each with a `result.json` manifest and a set of page screenshot images. The manifest format:

```json
{
  "urls": ["https://brand.com/step1", "..."],
  "is_done": true,
  "final_result": "[{\"subscription_name\": \"...\", \"subscription_duration\": \"...\", \"introductory_price\": \"...\"}]"
}
```

## Tests

```bash
docker compose run back python manage.py test -v3 apps/emails/tests
```

## Linting

```bash
flake8 .
```
