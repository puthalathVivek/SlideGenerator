import hashlib, json
from redis import Redis
from settings import settings

redis = Redis.from_url(settings.redis_url, decode_responses=True)

CACHE_PREFIX = "pptgen:cache:"
STATUS_KEY = "pptgen:status:{}"
RESULT_KEY = "pptgen:result:{}"


def request_hash(payload: dict) -> str:
    norm = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(norm.encode()).hexdigest()


def cache_get(key: str) -> str | None:
    return redis.get(CACHE_PREFIX + key)


def cache_set(key: str, value: str, ttl: int | None = None):
    redis.setex(CACHE_PREFIX + key, ttl or settings.cache_ttl, value)
