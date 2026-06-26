from repositories.cache_repository import CacheRepository
from repositories.client_repository import ClientRepository
from services.redis_lua_service import RedisLuaService
from config.settings import settings


class RateLimitService:
    def __init__(self, client_repo: ClientRepository, cache_repo: CacheRepository, lua_service: RedisLuaService):
        self.client_repo = client_repo
        self.cache_repo = cache_repo
        self.lua_service = lua_service

    def check(self, client_id: str, path: str) -> dict:
        config = self.cache_repo.get_client_config(client_id)

        if config is None:
            client = self.client_repo.get_by_client_id(client_id)
            if client:
                config = {
                    "maxRequests": client.max_requests,
                    "windowSeconds": client.window_seconds,
                }
                self.cache_repo.set_client_config(client_id, config)
            else:
                config = {
                    "maxRequests": settings.default_rate_limit_max_requests,
                    "windowSeconds": settings.default_rate_limit_window_seconds,
                }

        return self.lua_service.check_rate_limit(
            client_id, path, config["maxRequests"], config["windowSeconds"]
        )
