# modular/tests/loadtest_suggest.py

import asyncio
import time
import aiohttp

SCRAPER_URL = "http://127.0.0.1:8012/suggest"
CONCURRENCY = 20
QUERY = {"query": "Goa"}

async def fetch_suggest(session, idx):
    start = time.perf_counter()
    async with session.get(SCRAPER_URL, params=QUERY) as resp:
        data = await resp.json()
    elapsed = time.perf_counter() - start
    print(f"[{idx}] {resp.status} in {elapsed:.2f}s, {len(data.get('items', []))} items")
    return elapsed

async def main():
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_suggest(session, i) for i in range(CONCURRENCY)]
        times = await asyncio.gather(*tasks)
    print(f"\nAvg latency: {sum(times)/len(times):.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
