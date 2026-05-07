import os

import redis

_url = os.getenv("REDIS_URL", "redis://redis:6379/2")
redis_client: redis.Redis = redis.from_url(_url, decode_responses=True)
