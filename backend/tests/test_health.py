from fastapi.testclient import TestClient


def test_home_endpoint(
    client: TestClient
):
    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": (
            "Welcome to TPQ Student Management System"
        )
    }


def test_health_endpoint(
    client: TestClient
):
    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }
