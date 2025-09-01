# modular/tests/loadtest_chat_stream.py

import asyncio
import time
import aiohttp

GATEWAY_URL = "http://127.0.0.1:8010/chat/stream"
CONCURRENCY = 20
MESSAGE = {"message": "Tell me about Goa"}

async def fetch_chat_stream(session, idx):
    start = time.perf_counter()
    async with session.post(GATEWAY_URL, json=MESSAGE) as resp:
        text = await resp.text()
    elapsed = time.perf_counter() - start
    print(f"[{idx}] {resp.status} in {elapsed:.2f}s, {len(text)} bytes")
    return elapsed

async def main():
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_chat_stream(session, i) for i in range(CONCURRENCY)]
        times = await asyncio.gather(*tasks)
    print(f"\nAvg latency: {sum(times)/len(times):.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
