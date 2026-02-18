from __future__ import annotations

import json
import uuid
from contextlib import asynccontextmanager
from typing import Any, AsyncGenerator

import httpx
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse, Response, StreamingResponse

from .schemas import SummarizeRequest, SummarizeResponse
from .settings import settings


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        app.state.http_client = client
        yield


app = FastAPI(
    title="vLLM OpenAI-Compatible Gateway",
    version="1.0.0",
    lifespan=lifespan,
)


def _auth_headers() -> dict[str, str]:
    if settings.vllm_api_key and settings.vllm_api_key != "EMPTY":
        return {"Authorization": f"Bearer {settings.vllm_api_key}"}
    return {}


def _normalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    if "model" not in payload or not payload.get("model"):
        payload["model"] = settings.default_model
    return payload


def _request_id() -> str:
    return str(uuid.uuid4())


@app.get("/")
async def root() -> dict[str, str]:
    return {"service": "vllm-openai-gateway", "status": "ok"}


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    client: httpx.AsyncClient = app.state.http_client
    try:
        r = await client.get(f"{settings.vllm_base_url}/models", headers=_auth_headers())
        if r.status_code >= 400:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Upstream unhealthy: {r.text}",
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Upstream unavailable: {exc}",
        ) from exc
    return {"status": "ok"}


@app.get("/v1/models")
async def list_models() -> Response:
    client: httpx.AsyncClient = app.state.http_client
    r = await client.get(f"{settings.vllm_base_url}/models", headers=_auth_headers())
    return Response(
        content=r.content,
        status_code=r.status_code,
        media_type=r.headers.get("content-type", "application/json"),
    )


@app.post("/v1/chat/completions")
async def chat_completions(request: Request) -> Response:
    request_id = _request_id()
    client: httpx.AsyncClient = app.state.http_client

    try:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="JSON body must be an object.")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid JSON: {exc}") from exc

    payload = _normalize_payload(payload)
    stream = bool(payload.get("stream", False))
    headers = {"Content-Type": "application/json", **_auth_headers()}
    upstream_url = f"{settings.vllm_base_url}/chat/completions"

    if not stream:
        r = await client.post(upstream_url, json=payload, headers=headers)
        return JSONResponse(
            status_code=r.status_code,
            content=r.json(),
            headers={"x-request-id": request_id},
        )

    req = client.build_request("POST", upstream_url, json=payload, headers=headers)
    upstream = await client.send(req, stream=True)

    if upstream.status_code >= 400:
        body = await upstream.aread()
        await upstream.aclose()
        return Response(
            content=body,
            status_code=upstream.status_code,
            media_type=upstream.headers.get("content-type", "application/json"),
            headers={"x-request-id": request_id},
        )

    async def chunk_generator() -> AsyncGenerator[bytes, None]:
        try:
            async for chunk in upstream.aiter_bytes():
                yield chunk
        finally:
            await upstream.aclose()

    return StreamingResponse(
        chunk_generator(),
        media_type=upstream.headers.get("content-type", "text/event-stream"),
        headers={"x-request-id": request_id},
    )


@app.post("/api/summarize", response_model=SummarizeResponse)
async def summarize(payload: SummarizeRequest) -> SummarizeResponse:
    style_instruction = (
        "Return concise bullet points."
        if payload.style.lower() == "bullet"
        else "Return one concise paragraph."
    )
    prompt = (
        "You summarize technical text for busy engineers.\n"
        f"{style_instruction}\n\n"
        f"Text:\n{payload.text}"
    )

    chat_payload = {
        "model": settings.default_model,
        "messages": [
            {"role": "system", "content": "You are an accurate summarization assistant."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.1,
        "max_tokens": payload.max_tokens,
    }

    client: httpx.AsyncClient = app.state.http_client
    r = await client.post(
        f"{settings.vllm_base_url}/chat/completions",
        json=chat_payload,
        headers={"Content-Type": "application/json", **_auth_headers()},
    )
    r.raise_for_status()
    data = r.json()
    summary = data["choices"][0]["message"]["content"]

    return SummarizeResponse(summary=summary, model=chat_payload["model"])
