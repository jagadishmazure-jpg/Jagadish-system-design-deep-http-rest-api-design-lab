# Jagadish-system-design-deep-http-rest-api-design-lab

By Aventure Cloud

## HTTP and REST API Design

A small in-process request router for a fictional NorthHarvest orders API: path parameters, method handling, status codes (200/201/400/404/405/429), cursor-free offset pagination with validation, and a token-bucket rate limiter with injected time.

All data is fictional (NorthHarvest) and offline. Standard library only;
no keys, no live services.

## Run it

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py
uv run --with pytest python -m pytest -q
```

The demo prints the real behaviour of the code. The evaluation gate checks
that behaviour and prints PASS only when every check holds.

## Layout

- `http_rest_api/core.py` — the implementation
- `tests/test_core.py` — the test suite
- `scripts/demo.py` — runnable demonstration
- `scripts/eval_gate.py` — evaluation gate

## Honest limits

No HTTP server is started and no network is touched; requests are plain dictionaries routed in process. The rate limiter takes an injected clock so tests are deterministic.
