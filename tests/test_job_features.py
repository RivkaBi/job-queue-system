import uuid
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def email_payload(key: str, priority: int = 10):
    return {
        "idempotency_key": key,
        "type": "EMAIL",
        "payload": {
            "to": "test@example.com",
            "subject": "test",
            "body": "hello",
        },
        "priority": priority,
        "max_attempts": 3,
        "scheduled_at": None,
    }


def test_get_job_by_id():
    key = f"get-job-{uuid.uuid4()}"

    create_response = client.post("/jobs", json=email_payload(key))
    assert create_response.status_code == 200

    job_id = create_response.json()["id"]

    get_response = client.get(f"/jobs/{job_id}")

    assert get_response.status_code == 200
    assert get_response.json()["id"] == job_id


def test_list_jobs():
    response = client.get("/jobs")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_retry_failed_or_reject_non_failed_job():
    key = f"retry-job-{uuid.uuid4()}"

    create_response = client.post("/jobs", json=email_payload(key))
    assert create_response.status_code == 200

    job_id = create_response.json()["id"]

    retry_response = client.post(f"/jobs/{job_id}/retry")

    assert retry_response.status_code in {200, 409}


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert "jobs" in data

def test_create_scheduled_job():
    key = f"scheduled-job-{uuid.uuid4()}"
    future_time = (datetime.utcnow() + timedelta(hours=1)).isoformat()

    payload = email_payload(key)
    payload["scheduled_at"] = future_time

    response = client.post("/jobs", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "SCHEDULED"
    assert data["scheduled_at"] is not None