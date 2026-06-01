import asyncio
import random


async def handle_webhook(payload: dict) -> dict:
    await asyncio.sleep(1)

    if random.random() < 0.2:
        raise RuntimeError("Simulated webhook failure")

    return {
        "url": payload["url"],
        "status_code": 200,
        "delivered": True,
    }