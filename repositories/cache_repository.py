import json

from config.redis import redis
from config.settings import settings


class CacheRepository:
    def __init__(self):
        self.client = redis

    def get_client_config(self, client_id: str) -> dict | None:
        data = self.client.get(f"client-config:{client_id}")
        if data:
            return json.loads(data)
        return None

    def set_client_config(self, client_id: str, config: dict) -> None:
        self.client.set(
            f"client-config:{client_id}",
            json.dumps(config),
            ex=settings.client_config_cache_ttl,
        )
