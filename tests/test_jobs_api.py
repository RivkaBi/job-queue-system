import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_job():
    key = f"test-job-{uuid.uuid4()}"

    response = client.post(
        "/jobs",
        json={
            "idempotency_key": key,
            "type": "EMAIL",
            "payload": {
                "to": "test@example.com",
                "subject": "test",
                "body": "hello",
            },
            "priority": 10,
            "max_attempts": 3,
            "scheduled_at": None,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["idempotency_key"] == key
    assert data["type"] == "EMAIL"
    assert data["status"] in {
        "PENDING",
        "PROCESSING",
        "COMPLETED",
    }
    assert data["attempts"] >= 0


def test_idempotency_same_request():
    key = f"idem-test-{uuid.uuid4()}"

    payload = {
        "idempotency_key": key,
        "type": "EMAIL",
        "payload": {
            "to": "test@example.com",
            "subject": "test",
            "body": "hello",
        },
        "priority": 10,
        "max_attempts": 3,
        "scheduled_at": None,
    }

    first = client.post("/jobs", json=payload)
    second = client.post("/jobs", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200

    first_data = first.json()
    second_data = second.json()

    assert first_data["id"] == second_data["id"]
def test_idempotency_conflict():
    key = f"conflict-test-{uuid.uuid4()}"

    first_payload = {
        "idempotency_key": key,
        "type": "EMAIL",
        "payload": {
            "to": "test@example.com",
            "subject": "test",
            "body": "hello",
        },
        "priority": 10,
        "max_attempts": 3,
        "scheduled_at": None,
    }

    second_payload = {
        **first_payload,
        "payload": {
            "to": "other@example.com",
            "subject": "test",
            "body": "hello",
        },
    }

    first = client.post("/jobs", json=first_payload)
    second = client.post("/jobs", json=second_payload)

    assert first.status_code == 200
    assert second.status_code == 409
    assert second.json()["detail"] == (
        "Idempotency key already used with different request"
    )

def test_cancel_pending_job():
    key = f"cancel-test-{uuid.uuid4()}"

    create_response = client.post(
        "/jobs",
        json={
            "idempotency_key": key,
            "type": "EMAIL",
            "payload": {
                "to": "test@example.com",
                "subject": "test",
                "body": "hello",
            },
            "priority": 10,
            "max_attempts": 3,
            "scheduled_at": None,
        },
    )

    assert create_response.status_code == 200

    job_id = create_response.json()["id"]

    cancel_response = client.post(f"/jobs/{job_id}/cancel")

    assert cancel_response.status_code in {200, 409}

    if cancel_response.status_code == 200:
        assert cancel_response.json()["status"] == "CANCELLED"