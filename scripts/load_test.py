import argparse
import asyncio
import statistics
import time

import httpx


async def one_request(client: httpx.AsyncClient, url: str, payload: dict) -> float:
    start = time.perf_counter()
    r = await client.post(url, json=payload)
    r.raise_for_status()
    return time.perf_counter() - start


async def run_load(base_url: str, requests: int, concurrency: int, model: str) -> None:
    sem = asyncio.Semaphore(concurrency)
    url = f"{base_url}/v1/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "Explain vLLM in two sentences."}],
        "temperature": 0.2,
        "max_tokens": 90,
    }

    latencies: list[float] = []

    async with httpx.AsyncClient(timeout=120.0) as client:
        async def worker() -> None:
            async with sem:
                latency = await one_request(client, url, payload)
                latencies.append(latency)

        await asyncio.gather(*[worker() for _ in range(requests)])

    p50 = statistics.median(latencies)
    p95 = sorted(latencies)[int(len(latencies) * 0.95) - 1]
    print(f"Requests: {requests}")
    print(f"Concurrency: {concurrency}")
    print(f"Latency p50: {p50:.2f}s")
    print(f"Latency p95: {p95:.2f}s")
    print(f"Mean latency: {statistics.mean(latencies):.2f}s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Simple async load script for gateway.")
    parser.add_argument("--base-url", default="http://localhost:8080")
    parser.add_argument("--requests", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    args = parser.parse_args()
    asyncio.run(run_load(args.base_url, args.requests, args.concurrency, args.model))


if __name__ == "__main__":
    main()
