import os
import pytest
from fastapi.testclient import TestClient

from main import app
from config.database import Base, get_engine
from config.redis import redis
from config.settings import settings


client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    yield
    redis.flushdb()
    Base.metadata.drop_all(bind=engine)


class TestClientRegistration:
    def test_register_client_success(self):
        response = client.post("/api/v1/clients", json={
            "clientId": "test-client",
            "apiKey": "test-api-key",
            "maxRequests": 10,
            "windowSeconds": 60,
        })
        assert response.status_code == 201
        data = response.json()
        assert data["clientId"] == "test-client"
        assert data["maxRequests"] == 10
        assert data["windowSeconds"] == 60
        assert "apiKey" not in data

    def test_register_client_duplicate_client_id(self):
        client.post("/api/v1/clients", json={
            "clientId": "dup-client",
            "apiKey": "key-1",
            "maxRequests": 5,
            "windowSeconds": 60,
        })
        response = client.post("/api/v1/clients", json={
            "clientId": "dup-client",
            "apiKey": "key-2",
            "maxRequests": 10,
            "windowSeconds": 30,
        })
        assert response.status_code == 409
        assert "error" in response.json()

    def test_register_client_duplicate_api_key(self):
        client.post("/api/v1/clients", json={
            "clientId": "client-1",
            "apiKey": "same-key",
            "maxRequests": 5,
            "windowSeconds": 60,
        })
        response = client.post("/api/v1/clients", json={
            "clientId": "client-2",
            "apiKey": "same-key",
            "maxRequests": 10,
            "windowSeconds": 30,
        })
        assert response.status_code == 409
        assert "error" in response.json()


class TestRateLimitCheck:
    def test_check_allows_request_within_limit(self):
        client.post("/api/v1/clients", json={
            "clientId": "limit-client",
            "apiKey": "test-key",
            "maxRequests": 5,
            "windowSeconds": 60,
        })
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "limit-client",
            "path": "/api/test",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is True
        assert data["remainingRequests"] >= 0
        assert "resetTime" in data

    def test_check_blocks_when_limit_exceeded(self):
        client.post("/api/v1/clients", json={
            "clientId": "tight-client",
            "apiKey": "test-key",
            "maxRequests": 2,
            "windowSeconds": 60,
        })
        for _ in range(2):
            client.post("/api/v1/ratelimit/check", json={
                "clientId": "tight-client",
                "path": "/api/test",
            })
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "tight-client",
            "path": "/api/test",
        })
        assert response.status_code == 429
        data = response.json()
        assert data["allowed"] is False
        assert "retryAfter" in data
        assert "resetTime" in data

    def test_check_uses_default_config_for_unknown_client(self):
        client.post("/api/v1/clients", json={
            "clientId": "limited-unknown",
            "apiKey": "test-key-unknown",
            "maxRequests": 2,
            "windowSeconds": 60,
        })
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "limited-unknown",
            "path": "/api/test",
        })
        assert response.status_code == 200
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "limited-unknown",
            "path": "/api/test",
        })
        assert response.status_code == 200
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "limited-unknown",
            "path": "/api/test",
        })
        assert response.status_code == 429


class TestValidation:
    def test_missing_client_id_returns_400(self):
        response = client.post("/api/v1/ratelimit/check", json={
            "path": "/api/test",
        })
        assert response.status_code == 400
        assert "error" in response.json()

    def test_missing_path_returns_400(self):
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "test-client",
        })
        assert response.status_code == 400
        assert "error" in response.json()

    def test_empty_client_id_returns_400(self):
        response = client.post("/api/v1/ratelimit/check", json={
            "clientId": "",
            "path": "/api/test",
        })
        assert response.status_code == 400
        assert "error" in response.json()

    def test_registration_empty_api_key_returns_400(self):
        response = client.post("/api/v1/clients", json={
            "clientId": "test-client",
            "apiKey": "",
            "maxRequests": 10,
            "windowSeconds": 60,
        })
        assert response.status_code == 400
        assert "error" in response.json()


class TestRedisIntegration:
    def test_rate_limit_state_stored_in_redis(self):
        client.post("/api/v1/clients", json={
            "clientId": "redis-test",
            "apiKey": "test-key",
            "maxRequests": 3,
            "windowSeconds": 60,
        })
        client.post("/api/v1/ratelimit/check", json={
            "clientId": "redis-test",
            "path": "/api/redis-test",
        })
        keys = redis.keys("ratelimit:redis-test:/api/redis-test")
        assert len(keys) > 0
