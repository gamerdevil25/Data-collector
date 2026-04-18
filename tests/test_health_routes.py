from fastapi.testclient import TestClient

from app.api.server import app


def test_health_and_readiness_endpoints():
    client = TestClient(app)

    health_response = client.get("/health")
    readiness_response = client.get("/health/ready")

    assert health_response.status_code == 200
    assert health_response.json()["status"] == "ok"
    assert "recent_artifacts" in health_response.json()

    assert readiness_response.status_code == 200
    payload = readiness_response.json()
    assert payload["ready"] is True
    assert payload["pipeline_ready"] is True
    assert payload["storage_ready"] is True
