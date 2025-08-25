import os
from pydantic import BaseModel


class Settings(BaseModel):
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379/0")
    cache_ttl: int = int(os.getenv("CACHE_TTL_SECONDS", "86400"))
    generated_dir: str = "/workspace/generated"


settings = Settings()
