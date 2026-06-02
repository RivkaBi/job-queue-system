from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_job_statistics():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert "total_jobs" in data
    assert "jobs" in data

    assert "SCHEDULED" in data["jobs"]
    assert "PENDING" in data["jobs"]
    assert "PROCESSING" in data["jobs"]
    assert "COMPLETED" in data["jobs"]
    assert "FAILED" in data["jobs"]
    assert "CANCELLED" in data["jobs"]

    assert isinstance(data["total_jobs"], int)