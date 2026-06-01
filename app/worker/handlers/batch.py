import asyncio


async def handle_batch(payload: dict) -> dict:
    items = payload["items"]
    processed = []

    for index, item in enumerate(items, start=1):
        await asyncio.sleep(0.2)
        processed.append(
            {
                "index": index,
                "item": item,
                "status": "processed",
            }
        )

    return {
        "total": len(items),
        "processed": len(processed),
        "items": processed,
    }