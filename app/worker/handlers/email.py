import asyncio
import uuid


async def handle_email(payload: dict) -> dict:
    await asyncio.sleep(1)

    return {
        "message_id": str(uuid.uuid4()),
        "to": payload["to"],
    }