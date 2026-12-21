# Service Routing Gateway

A compact API traffic router with a fixed service registry and practical traffic protection.

## Features
- Configured upstream routing with no arbitrary target input
- API-key access control, per-client rate limiting and request IDs
- Health and traffic metrics
- Upstream timeout/error mapping

## Version 2 features

Circuit breaker with cooldown and half-open probes; optional bounded public GET cache, invalidated on writes; authenticated operations dashboard at /operations. Cache disabled by default; opt in via PUBLIC_CACHE_TTL. Only upstream responses explicitly marked public with no Vary or Set-Cookie are eligible.

## Architecture

- `app.py`: HTTP routing, input models, application lifecycle.
- `resilience.py`: domain logic and extended features.
- `test_app.py` and `test_extended.py`: regression and feature integration tests.
- `Dockerfile`: reproducible container setup.

## Version 3 features

Per-service rolling latency/error summaries, authenticated health fan-out, bounded streaming request input and configurable GET-only retry. No retries on writes. Set GATEWAY_RETRIES to 0–2.

New modules: `telemetry.py`, `upstream.py`. See [architecture and API workflow](ARCHITECTURE.md). Run `python example_client.py` against a running local application.

## Run locally

Requires Python 3.11+.

```bash
python -m venv .venv
# Activate the environment, then:
pip install -r requirements.txt
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the API reference. Set GATEWAY_KEY and CATALOG_URL/ORDERS_URL in the environment. The configured upstreams must be trusted HTTP service URLs. Send GATEWAY_KEY using the X-API-Key HTTP header. Gateway metrics and proxy routes require that key.

## Tests

```bash
python -m unittest discover -v
```

## Scope

This application is intended for local development and demonstration. It is not production-ready. Dependencies have their own licenses.
