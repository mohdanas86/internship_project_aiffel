# Internship Backend Assignment - Django

Production-minded Django backend for handling:

- `POST /upload-image`
- `POST /upload-signal`

The implementation follows clean architecture principles with clear separation between API, domain services, and persistence.

Database requirement for this assignment: PostgreSQL is the primary and expected database backend.

## 1) System Design Overview

### Goals

- Keep API layer thin and declarative
- Move business logic into domain services
- Persist request metadata/results for traceability
- Return consistent, structured JSON for success and error cases
- Keep architecture ready for async processing and cloud storage migration

### High-Level Flow

1. Client sends request to endpoint.
2. DRF serializer validates schema and input shape.
3. Domain service applies business rules and processing logic.
4. Upload metadata and results are stored in `UploadRecord`.
5. API returns standardized response structure.

### Layering

- `apps/uploads/api/*`: transport layer (HTTP, serializers, views)
- `apps/uploads/domain/*`: domain/business logic (image and signal processing)
- `apps/uploads/models.py`: persistence schema
- `shared/api/*`: cross-cutting response and exception handling

## 2) Project Structure

```text
internship_project_aiffel/
  manage.py
  requirements.txt
  .env.example
  config/
    settings/
      base.py
      dev.py
      prod.py
    urls.py
    asgi.py
    wsgi.py
  shared/
    api/
      exceptions.py
      responses.py
  apps/
    uploads/
      api/
        serializers.py
        urls.py
        views.py
      domain/
        services.py
      migrations/
        0001_initial.py
      tests/
        test_upload_api.py
      admin.py
      apps.py
      models.py
```

## 3) API Design

## `POST /upload-image`

### Request

- Content type: `multipart/form-data`
- Field:
  - `image`: binary image file

### Validation Rules

- Max size: 5 MB
- Allowed MIME types:
  - `image/jpeg`
  - `image/png`
  - `image/webp`

### Success Response (`201`)

```json
{
  "success": true,
  "message": "Image uploaded successfully",
  "data": {
    "upload_id": "uuid",
    "upload_type": "IMAGE",
    "filename": "sample.png",
    "content_type": "image/png",
    "size_bytes": 12345,
    "checksum_sha256": "...",
    "file_url": "http://localhost:8000/media/uploads/images/...",
    "analysis": {
      "width": 80,
      "height": 60,
      "format": "PNG",
      "mode": "RGB"
    },
    "created_at": "2026-04-18T00:00:00+00:00"
  }
}
```

### Error Response (`400`)

```json
{
  "success": false,
  "message": "Validation error",
  "errors": {
    "image": ["Unsupported file type 'text/plain'. Allowed: image/jpeg, image/png, image/webp."]
  }
}
```

## `POST /upload-signal`

### Request

- Content type: `application/json`
- Body:

```json
{
  "signal_name": "ecg",
  "sampling_rate_hz": 250,
  "values": [0.1, 0.3, -0.2, -0.5, 0.4, 0.6, -0.1, -0.3, 0.2, 0.5]
}
```

### Validation Rules

- `signal_name`: required, max length 120
- `sampling_rate_hz`: float, min 0.1, max 1,000,000
- `values`: list of finite floats, min length 10, max length 100,000

### Processing

Current placeholder processing computes:

- `count`
- `duration_seconds`
- `min`, `max`, `mean`, `std_dev`
- `rms`
- `peak_to_peak`
- `zero_crossings`

### Success Response (`201`)

```json
{
  "success": true,
  "message": "Signal uploaded and processed successfully",
  "data": {
    "upload_id": "uuid",
    "upload_type": "SIGNAL",
    "signal_name": "ecg",
    "sampling_rate_hz": 250,
    "metrics": {
      "count": 10,
      "duration_seconds": 0.04,
      "min": -0.5,
      "max": 0.6,
      "mean": 0.1,
      "std_dev": 0.380789,
      "rms": 0.3937,
      "peak_to_peak": 1.1,
      "zero_crossings": 3
    },
    "created_at": "2026-04-18T00:00:00+00:00"
  }
}
```

## 4) Data Model

`UploadRecord` stores all inbound upload metadata and computed results.

Key fields:

- `id` (UUID, PK)
- `upload_type` (`IMAGE` or `SIGNAL`)
- file metadata (`file`, `content_type`, `size_bytes`, `checksum_sha256`)
- signal metadata (`signal_name`, `sampling_rate_hz`, `signal_values`)
- processing fields (`processing_status`, `result`, `error_message`)
- audit timestamps (`created_at`, `updated_at`)

This gives traceability and supports retry/reprocessing workflows.

## 5) Local Setup and Run

### Start PostgreSQL

You can use any local PostgreSQL instance, or run one with Docker:

```bash
docker compose up -d postgres
```

Default DB config expected by `.env.example`:

- host: `127.0.0.1`
- port: `5432`
- database: `aiffel_uploads`
- user: `postgres`
- password: your local PostgreSQL password

Create a `.env` file from `.env.example` and set the real PostgreSQL credentials.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

If you see `password authentication failed for user "postgres"`, update `DB_USER` and `DB_PASSWORD` in `.env` to match your local PostgreSQL instance.

Health check: `GET /health`

## 6) Testing

```bash
python manage.py test apps.uploads.tests
```

Current tests cover:

- image upload success
- image validation failure
- signal upload success
- signal validation failure

## 7) Security and Production Readiness

Implemented baseline:

- environment-based settings split (`dev.py`, `prod.py`)
- centralized error format
- bounded upload sizes
- strict MIME checks for image endpoint
- secure production flags in `prod.py`
- structured logging config

Recommended next upgrades:

- token-based auth (JWT or OAuth2)
- API rate limiting and abuse protection
- malware scanning for uploaded files
- pre-signed upload URLs (S3/GCS)
- idempotency keys for safe retries

## 8) Scalability Path

1. Move heavy processing to Celery workers and Redis queue.
2. Store files in object storage (S3/GCS), not local disk.
3. Add async status endpoints (`/uploads/{id}/status`).
4. Add observability stack (OpenTelemetry, Prometheus, Sentry).
5. Add PostgreSQL read replicas and table partitioning for high-volume upload records.

## 9) Interview Talking Points

- Why a service layer: keeps view/controller thin and testable.
- Why unified response contract: predictable clients and easier error handling.
- Why persist results: enables auditing, retries, debugging, and analytics.
- How to scale: decouple ingestion from processing via queue-driven architecture.
