from unittest.mock import Mock, patch

from services.rate_limit_service import RateLimitService
from config.settings import settings


class TestRateLimitService:
    def test_check_with_cached_config(self):
        client_repo = Mock()
        cache_repo = Mock()
        lua_service = Mock()

        cache_repo.get_client_config.return_value = {
            "maxRequests": 10,
            "windowSeconds": 60,
        }
        lua_service.check_rate_limit.return_value = {
            "allowed": True,
            "remainingRequests": 9,
            "resetTime": "2024-01-01T00:00:00+00:00",
        }

        service = RateLimitService(client_repo, cache_repo, lua_service)
        result = service.check("test-client", "/api/test")

        assert result["allowed"] is True
        assert result["remainingRequests"] == 9
        cache_repo.get_client_config.assert_called_once_with("test-client")
        lua_service.check_rate_limit.assert_called_once_with("test-client", "/api/test", 10, 60)
        client_repo.get_by_client_id.assert_not_called()

    def test_check_with_db_fallback(self):
        client_repo = Mock()
        cache_repo = Mock()
        lua_service = Mock()

        cache_repo.get_client_config.return_value = None
        mock_client = Mock()
        mock_client.max_requests = 20
        mock_client.window_seconds = 30
        client_repo.get_by_client_id.return_value = mock_client
        lua_service.check_rate_limit.return_value = {
            "allowed": True,
            "remainingRequests": 19,
            "resetTime": "2024-01-01T00:00:00+00:00",
        }

        service = RateLimitService(client_repo, cache_repo, lua_service)
        result = service.check("test-client", "/api/test")

        assert result["allowed"] is True
        client_repo.get_by_client_id.assert_called_once_with("test-client")
        cache_repo.set_client_config.assert_called_once_with("test-client", {
            "maxRequests": 20,
            "windowSeconds": 30,
        })

    def test_check_with_default_config(self):
        client_repo = Mock()
        cache_repo = Mock()
        lua_service = Mock()

        cache_repo.get_client_config.return_value = None
        client_repo.get_by_client_id.return_value = None
        lua_service.check_rate_limit.return_value = {
            "allowed": False,
            "retryAfter": 30,
            "resetTime": "2024-01-01T00:00:30+00:00",
        }

        service = RateLimitService(client_repo, cache_repo, lua_service)
        result = service.check("unknown-client", "/api/test")

        assert result["allowed"] is False
        lua_service.check_rate_limit.assert_called_once_with(
            "unknown-client", "/api/test",
            settings.default_rate_limit_max_requests,
            settings.default_rate_limit_window_seconds,
        )

    def test_check_rejected_response_structure(self):
        client_repo = Mock()
        cache_repo = Mock()
        lua_service = Mock()

        cache_repo.get_client_config.return_value = {
            "maxRequests": 5,
            "windowSeconds": 60,
        }
        lua_service.check_rate_limit.return_value = {
            "allowed": False,
            "retryAfter": 45,
            "resetTime": "2024-01-01T00:01:00+00:00",
        }

        service = RateLimitService(client_repo, cache_repo, lua_service)
        result = service.check("test-client", "/api/test")

        assert result["allowed"] is False
        assert result["retryAfter"] == 45
        assert "resetTime" in result
