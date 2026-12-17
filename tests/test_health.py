import app.main as main


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_ok_when_dependencies_are_available(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "checks": {
            "database": "ok",
            "redis": "ok",
        },
    }


def test_ready_returns_503_when_database_is_unavailable(client, monkeypatch):
    class UnavailableEngine:
        def connect(self):
            raise RuntimeError("internal database connection details")

    monkeypatch.setattr(main, "engine", UnavailableEngine())

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "status": "not_ready",
        "checks": {
            "database": "unavailable",
            "redis": "ok",
        },
    }
    assert "internal database connection details" not in response.text


def test_ready_returns_503_when_redis_is_unavailable(client, monkeypatch):
    def fail_ping():
        raise RuntimeError("internal Redis connection details")

    monkeypatch.setattr(main.redis_client, "ping", fail_ping)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "status": "not_ready",
        "checks": {
            "database": "ok",
            "redis": "unavailable",
        },
    }
    assert "internal Redis connection details" not in response.text


def test_ready_returns_503_when_both_dependencies_are_unavailable(
    client, monkeypatch
):
    class UnavailableEngine:
        def connect(self):
            raise RuntimeError("internal database connection details")

    def fail_ping():
        raise RuntimeError("internal Redis connection details")

    monkeypatch.setattr(main, "engine", UnavailableEngine())
    monkeypatch.setattr(main.redis_client, "ping", fail_ping)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == {
        "status": "not_ready",
        "checks": {
            "database": "unavailable",
            "redis": "unavailable",
        },
    }
    assert "internal database connection details" not in response.text
    assert "internal Redis connection details" not in response.text
