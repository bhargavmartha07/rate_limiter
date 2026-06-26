from datetime import datetime, timezone

from config.redis import redis


TOKEN_BUCKET_SCRIPT = """
local key = KEYS[1]
local max_requests = tonumber(ARGV[1])
local window_seconds = tonumber(ARGV[2])
local now = tonumber(ARGV[3])

local data = redis.call('HMGET', key, 'tokens', 'last_refill')
local tokens = tonumber(data[1])
local last_refill = tonumber(data[2])

if not tokens then
    tokens = max_requests
    last_refill = now
end

local elapsed = now - last_refill
local refill_rate = max_requests / window_seconds
local tokens_to_add = math.floor(elapsed * refill_rate)

if tokens_to_add > 0 then
    tokens = math.min(tokens + tokens_to_add, max_requests)
    last_refill = now
end

local reset_time = last_refill + window_seconds

if tokens >= 1 then
    tokens = tokens - 1
    redis.call('HMSET', key, 'tokens', tokens, 'last_refill', last_refill)
    redis.call('EXPIRE', key, window_seconds * 2)
    return {1, tokens, reset_time}
else
    return {0, 0, reset_time}
end
"""


class RedisLuaService:
    def __init__(self):
        self.client = redis
        self._script_hash = None

    def check_rate_limit(self, client_id: str, path: str, max_requests: int, window_seconds: int) -> dict:
        key = f"ratelimit:{client_id}:{path}"
        now = int(datetime.now(timezone.utc).timestamp())

        result = self.client.eval(
            TOKEN_BUCKET_SCRIPT,
            1,
            key,
            max_requests,
            window_seconds,
            now,
        )

        allowed, remaining, reset_ts = (int(v) for v in result)
        reset_time = datetime.fromtimestamp(reset_ts, tz=timezone.utc).isoformat()

        if allowed:
            return {
                "allowed": True,
                "remainingRequests": remaining,
                "resetTime": reset_time,
            }

        retry_after = max(1, int(reset_ts - now))
        return {
            "allowed": False,
            "retryAfter": retry_after,
            "resetTime": reset_time,
        }
