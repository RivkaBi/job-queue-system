import asyncio
import uuid


async def handle_report(payload: dict) -> dict:
    await asyncio.sleep(3)

    return {
        "report_name": payload["report_name"],
        "file_url": f"https://files.example.com/reports/{uuid.uuid4()}.pdf",
    }