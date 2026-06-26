import redis as redis_client

from config.settings import settings

redis = redis_client.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
)


def get_redis():
    return redis
