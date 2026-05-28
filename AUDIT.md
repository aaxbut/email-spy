# Backend Audit — email-spy

**Date:** 2026-05-28  
**Auditor perspective:** Senior backend developer  
**Stack:** Django 5.0, DRF, Celery, PostgreSQL, Redis, Azure Blob Storage, Stripe, Gmail API

---

## Summary

The project is a reasonably well-structured SaaS API for email intelligence and funnel tracking. The core architecture (Django apps, Celery beat, JWT auth, Azure storage) is sound. However there are several **critical security vulnerabilities**, a handful of crash-level bugs in webhook and task code, meaningful performance problems in the Celery task, and almost no test coverage outside of the emails app.

---

## 1. Critical Security Issues

### 1.1 Stripe Webhook Has No Signature Verification

**File:** `apps/accounts/views.py` — `StripeWebHookView.post()`

The webhook handler accepts any POST request and acts on it. There is no call to `stripe.Webhook.construct_event()` to validate the `Stripe-Signature` header. Any attacker who can reach `/api/v1/stripe/stripe-webhook/` can forge arbitrary events to:
- Set `expires_at` to a future date (bypassing subscription expiry)
- Add credits to any account
- Remove credits from accounts

**Fix:** Validate every incoming event before processing it.

```python
payload = request.body
sig_header = request.headers.get("Stripe-Signature")
try:
    event = stripe.Webhook.construct_event(
        payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
    )
except (ValueError, stripe.error.SignatureVerificationError):
    return Response(status=status.HTTP_400_BAD_REQUEST)
data = event
```

---

### 1.2 Hardcoded Webhook Secret in Source Code

**File:** `apps/core/middleware.py` — `DeviceIdMiddleware`

```python
if web_hook_key != 'a266aa02-02ab-4af2-a1a6-c653464e9e79':
```

A static secret is committed to the repository. Any developer or CI system that has ever had read access to the repo knows this credential. Move it to an environment variable immediately and rotate the value.

---

### 1.3 `ALLOWED_HOSTS = ['*']` Hardcoded in Settings

**File:** `config/settings.py`

```python
ALLOWED_HOSTS = ['*', ]
```

This permits HTTP Host header injection attacks. It should be an explicit list in production, loaded from an environment variable.

---

### 1.4 Weak `SECRET_KEY` Fallback

**File:** `config/settings.py`

```python
SECRET_KEY = os.getenv("secret_key", "value")
```

If the env var is missing Django silently uses `"value"` as the secret key. All JWTs, sessions, and CSRF tokens are then cryptographically worthless. Raise an error on startup if the key is missing or too short.

---

### 1.5 `CORS_ORIGIN_ALLOW_ALL = True` Always Set

**File:** `config/settings.py` — bottom of file

```python
CORS_ORIGIN_ALLOW_ALL = True
```

This line is unconditional and overrides the earlier conditional `CORS_ALLOW_ALL_ORIGINS` logic, meaning every origin is always trusted regardless of environment.

---

### 1.6 JWT Refresh Token Not HTTP-Only

**File:** `config/settings.py`

```python
"JWT_AUTH_HTTPONLY": False,
```

The comment says this makes the refresh token accessible to JavaScript, but that defeats the purpose of storing tokens in cookies. Any XSS can steal the refresh token. Set to `True` and implement a dedicated refresh endpoint instead.

---

## 2. Crash-Level Bugs

### 2.1 NoneType Crash in `invoice.paid` Webhook Handler

**File:** `apps/accounts/views.py` — `StripeWebHookView.post()`

```python
settings = Settings.objects.filter(customer_id=customer_id).first()
settings.expires_at = datetime.fromtimestamp(expires_at)   # crashes if settings is None
settings.save()
```

If `customer_id` is not found the queryset returns `None` and the next line raises `AttributeError`. Same pattern in the `customer.subscription.deleted` handler (guarded but inconsistently).

---

### 2.2 NoneType Crash in `checkout.session.completed` Handler

**File:** `apps/accounts/views.py` — `StripeWebHookView.post()`

```python
user = User.objects.filter(id=user_id).first()
user.settings.customer_id = customer_id   # crashes if user is None
```

If the webhook fires before the user is created, or with a spoofed `user_id`, this crashes.

---

### 2.3 `DeviceIdMiddleware` References a Non-Existent App

**File:** `apps/core/middleware.py`

```python
from apps.devices.models import Device
```

`apps.devices` is not in `INSTALLED_APPS`. This import will raise `ImportError` at startup if this middleware is ever added to `MIDDLEWARE`. It is currently dead code but should either be removed or the app should be registered.

---

### 2.4 `EmailMetadata.contains_plaintext` Is Non-Nullable but Never Set

**File:** `apps/emails/models.py` and `apps/emails/tasks.py`

The field is declared `blank=False, null=False` but `email_spy` creates `EmailMetadata` objects without setting it:

```python
email_meta = EmailMetadata(
    email=email_message,
    screenshot=File(...),
    email_body=decoded,
    raw=part,
    content_type=mime_type,
    subject=sent_subject
    # contains_plaintext is missing
)
```

This will raise an `IntegrityError` at the database level on every insert.

---

### 2.5 `upload_funnel` Index/URL Alignment Is Brittle

**File:** `apps/core/utils.py`

```python
for e, funnel in enumerate(sorted(os.listdir(...))):
    url = urls[e]
```

This assumes the sorted filesystem listing and the `urls` list in `result.json` are perfectly aligned. Any mismatch silently assigns the wrong URL to a page, or raises an `IndexError` if counts differ. There is no length check.

---

## 3. Performance Issues

### 3.1 Gmail Task Refetches Every Message on Every Run

**File:** `apps/emails/tasks.py` — `email_spy()`

`get_messages_ids()` pages through the entire inbox on each nightly run. For a large inbox this means thousands of API calls to Gmail. The Gmail API supports `historyId`-based incremental sync — store the latest `historyId` after each run and only fetch new messages on subsequent runs.

### 3.2 N+1 Query in Campaign List

**File:** `apps/funnels/serializers.py` — `CampaignSerializer.get_last_version()`

```python
def get_last_version(self, obj):
    return FunnelSerializer(obj.last_version).data
```

`last_version` is a property that hits the database for every campaign in the list:

```python
@property
def last_version(self):
    return self.funnels.order_by('-version').first()
```

Fix with `prefetch_related('funnels')` on the queryset and annotate the latest version in SQL.

### 3.3 Thread Snippet Grows Without Bound

**File:** `apps/emails/tasks.py`

```python
thread.snippet += f'-- {snippet} --'
thread.save()
```

This appends to the snippet on every task run for every message. After a few months the column will contain megabytes of text per thread.

### 3.4 `clear_temp_folder()` Wipes All of `/tmp`

**File:** `apps/emails/tasks.py`

```python
for obj in os.scandir(path='/tmp/'):
    ...
    os.remove(obj.path)
    shutil.rmtree(obj.path)
```

This removes everything in `/tmp/` including files created by other system processes. Scope cleanup to a dedicated subdirectory owned by this application.

---

## 4. Code Quality

### 4.1 `print()` in Production Code

`print()` is used throughout for logging in production code. This bypasses the logging configuration (formatters, log levels, handlers) and will not appear in structured logs.

Files affected:
- `apps/accounts/views.py` — `StripeWebHookView.post()`, `StripeSubscriptionView.get()`
- `apps/core/serializers.py` — `UserSerializer.get_credits()` (3 debug prints)
- `apps/funnels/views.py` — `TagsCampaignView.get_queryset()`

Replace all `print()` calls with `logger.info()` / `logger.debug()`.

### 4.2 `ProfileView.get()` Returns an Empty Dict

**File:** `apps/accounts/views.py`

```python
class ProfileView(APIView):
    def get(self, request, *args, **kwargs):
        return Response({}, status=status.HTTP_200_OK)
```

This endpoint is registered at `api/v1/auth/profile/` but returns nothing. It is either unfinished or should be removed.

### 4.3 Inconsistent Base Model Usage

Three separate base model strategies exist and are used inconsistently:

| Models | Base |
|---|---|
| `Thread`, `Email`, `Label`, `EmailMetadata` | Plain `models.Model` with auto-increment PK |
| `Brand`, `Domain`, `Funnel`, `Campaign`, `Page`, `Tag`, `Settings`, `Product` | `UUIDModel` (UUID PK + `updated_at`) |
| (unused in active code) | `BaseModel` (soft-delete) |

`BaseModel` provides soft-delete behaviour but is not used by any model that ships data. Consider consolidating to a single `BaseModel` that includes UUID PK, `created_at`, `updated_at`, and soft-delete.

### 4.4 `upload_funnel` Does Not Clean Up Extracted Temp Files

**File:** `apps/core/utils.py`

```python
funnel_zip.extractall(path=funnel_zip_path)
```

The extracted directory at `/tmp/<filename>` is never removed after processing. A second ZIP for a new zip file is created at `/tmp/<uuid>.zip` and is also not cleaned up. Over time this will fill disk.

### 4.5 `.flake8` Exclude Is Malformed

**File:** `.flake8`

```
exclude = tests, node_modules, migrationsapps
```

The word `migrationsapps` is a typo — there is a missing comma and space. The intended list is likely `tests, node_modules, migrations, apps`. As written, migrations are **not** excluded from linting.

### 4.6 Celery Beat Schedule File in `/tmp`

**File:** `docker-compose.yml` and `CLAUDE.md`

```
celery -A config:celery_app beat -l info -s /tmp/backend-celery-beat
```

The beat schedule database is stored in `/tmp`, which is cleared on container restarts and cleaned by `clear_temp_folder()`. After a restart Celery beat rebuilds it from scratch, but there is a window where the nightly task may not fire. Use a persistent volume path instead.

### 4.7 Stale Comment in `settings.py`

```python
# Generated by 'django-admin startproject' using Django 4.1.1.
```

The project runs Django 5.0. Minor but misleading.

---

## 5. Test Coverage

The CI pipeline only runs `apps/emails/tests`. The tests directory (`apps/emails/tests/`) appears to be empty or contains no test files — the test run in CI produces no output.

No test coverage exists for:
- **`apps/accounts`** — Stripe webhook logic (the most security-critical code)
- **`apps/funnels`** — Campaign unlocking, credit deduction, funnel upload
- **`apps/core`** — `upload_funnel()`, serializers, custom filters

At minimum, the Stripe webhook handler and credit deduction logic should have integration tests covering all three event types including edge cases (customer not found, invalid product code, double-payment).

---

## 6. Dependency Concerns

| Package | Pinned Version | Issue |
|---|---|---|
| `google-api-python-client` | `1.8.0` (2019) | Major version behind; API surface has changed significantly |
| `Pillow` | `9.3.0` | Multiple CVEs fixed in later versions; latest is 11.x |
| `celery` | `5.2.7` | Not latest stable (5.4.x) |
| `django-cors-headers` | `3.13.0` | Version 4.x released; API changes |
| `protobuf` | `3.20.3` | EOL; google packages require 4.x in newer versions |
| `ruff` | `0.15.14` | Installed but no `ruff.toml` or `pyproject.toml` configuration — runs with all defaults |

---

## 7. Infrastructure / DevOps

### 7.1 CI Registry Inconsistency

**File:** `.gitlab-ci.yml`

The `push_az_eu_north` job logs into `eunorthngrow.azurecr.io` but pushes to `host.azurecr.io`. One of these is wrong.

### 7.2 Docker Compose `networks` Block Is Unused

```yaml
networks:
  dev:
```

The network is declared but no service specifies `networks: [dev]`. All services share the default bridge network. Remove or wire up.

### 7.3 Redis Uses Hardcoded Password in docker-compose

```yaml
command: /bin/sh -c "redis-server --requirepass 123"
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', 'redis://:123@redis:6379/2')
```

Password `123` is hardcoded in both docker-compose and the settings default. The default should be removed and the password should come from `.env` only.

### 7.4 `env_file` Missing from Django and Celery Services

The `postgres` service loads `.env` via `env_file`, but the `back`, `celery_worker`, and `celery_beat` services only receive a few explicit environment variables. Secrets (Stripe keys, Azure credentials, Gmail token) must be injected via environment variables at runtime but there is no `env_file` or documented injection mechanism in the compose file.

---

## 8. Prioritized Remediation

| Priority | Issue | Effort |
|---|---|---|
| P0 | Add Stripe webhook signature verification | 1h |
| P0 | Remove hardcoded webhook secret; move to env var | 30m |
| P0 | Fix NoneType crashes in webhook handlers | 1h |
| P0 | Fix `ALLOWED_HOSTS` and `SECRET_KEY` fallback | 30m |
| P1 | Remove unconditional `CORS_ORIGIN_ALLOW_ALL = True` | 15m |
| P1 | Set `JWT_AUTH_HTTPONLY: True` | 15m |
| P1 | Fix `EmailMetadata.contains_plaintext` — set field in task or make nullable | 1h |
| P1 | Add temp directory cleanup in `upload_funnel` | 1h |
| P1 | Replace all `print()` with `logger.*` | 2h |
| P2 | Implement Gmail incremental sync with `historyId` | 1 day |
| P2 | Fix N+1 in campaign list with `prefetch_related` | 2h |
| P2 | Add webhook handler tests | 1 day |
| P2 | Fix `.flake8` exclude list | 5m |
| P2 | Move celery beat schedule file to persistent volume | 30m |
| P3 | Remove `DeviceIdMiddleware` dead code or install `apps.devices` | 1h |
| P3 | Consolidate `BaseModel` / `UUIDModel` strategy | 1 day |
| P3 | Upgrade `Pillow`, `google-api-python-client`, `protobuf` | 2h |
| P3 | Fix CI registry inconsistency | 15m |
