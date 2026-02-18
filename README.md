# vLLM OpenAI Gateway

A production-style starter project that serves an OpenAI-compatible API using `vLLM`, with a FastAPI gateway for health checks, request defaults, and custom product endpoints.

## Why This Project Stands Out

- Uses `vllm` in OpenAI-compatible mode.
- Adds a gateway layer for app-specific logic.
- Supports both normal and streaming chat completions.
- Includes Docker Compose, tests, smoke checks, and CI workflow.
- Includes a load script to demonstrate performance work.

## Architecture

```text
Client (OpenAI SDK / curl)
    -> FastAPI Gateway (:8080)
        -> vLLM OpenAI server (:8000, internal)
```

Gateway responsibilities:
- default model fallback
- stable app endpoints
- upstream health checks
- request tracing with `x-request-id`

## Project Layout

```text
vllm-openai-gateway/
  .env.example
  .gitignore
  docker-compose.yml
  Makefile
  README.md
  gateway/
    Dockerfile
    requirements.txt
    app/
      __init__.py
      main.py
      settings.py
      schemas.py
  clients/
    chat_demo.py
    stream_demo.py
  scripts/
    smoke_test.sh
    load_test.py
  tests/
    requirements-dev.txt
    test_gateway_unit.py
  configs/
    request_examples.http
  .github/workflows/
    ci.yml
```

## Prerequisites

- Docker + Docker Compose plugin
- NVIDIA GPU + NVIDIA Container Toolkit (for local GPU serving)

## Quick Start

1. Configure env:

```bash
cd /root/workspace/vllm-openai-gateway
cp .env.example .env
```

2. Start services:

```bash
make up
```

3. Check health:

```bash
curl http://localhost:8080/healthz
```

4. Test chat:

```bash
curl -s http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "Qwen/Qwen2.5-0.5B-Instruct",
    "messages": [{"role":"user","content":"Say hello in one sentence."}]
  }' | jq .
```

5. Run OpenAI Python client demo:

```bash
python clients/chat_demo.py
python clients/stream_demo.py
```

## Streaming Example

```bash
curl -N http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role":"user","content":"Write 5 tips for prompt engineering."}],
    "stream": true
  }'
```

## Load Test

```bash
python scripts/load_test.py --requests 20 --concurrency 5
```

## Local Gateway Dev (without Docker)

You can run gateway code locally and point it to an existing vLLM server.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r gateway/requirements.txt
uvicorn gateway.app.main:app --reload --port 8080
```

## Test & CI

Run unit tests:

```bash
pip install -r tests/requirements-dev.txt
pytest -q
```

CI (`.github/workflows/ci.yml`) validates syntax + unit tests on push/PR.
