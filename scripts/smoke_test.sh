#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:8080}"

echo "[1/3] Health check..."
curl -fsS "$BASE_URL/healthz" | jq .

echo "[2/3] List models..."
curl -fsS "$BASE_URL/v1/models" | jq '.data[0].id'

echo "[3/3] Chat completion..."
curl -fsS "$BASE_URL/v1/chat/completions" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role":"user","content":"Say hello in one sentence."}],
    "temperature": 0.1,
    "max_tokens": 40
  }' | jq '.choices[0].message.content'

echo "Smoke test passed."
