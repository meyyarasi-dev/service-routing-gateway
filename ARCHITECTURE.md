# Architecture and workflow

## Version 3 domain modules
telemetry.py, upstream.py

Per-service rolling latency/error summaries, authenticated health fan-out, bounded streaming request input and configurable GET-only retry. No retries on writes. Set GATEWAY_RETRIES to 0–2.

## Request lifecycle
HTTP input -> Pydantic validation -> route handler -> domain module -> response.
Persistent data, where supported, uses local SQLite. Input validation errors return 422, missing resources 404, and state conflicts 409.

## Example workflow
Start trusted upstream services and gateway -> call proxy -> inspect health and latency. The example performs health and metrics reads only.

Start the server following README, then run `python example_client.py`. It uses the APP_URL environment variable; authenticated services also require their configured API key.

## Verification
`python -m unittest discover -v` executes baseline, extended and advanced tests.
`test_advanced.py` covers the current feature set. No paid services are required for tests.

## Deployment boundaries
This application is designed for local development, not hardened distributed deployment. Use trusted local data and configure authentication, durable storage, backups and operational monitoring before any external deployment.
