import redis.asyncio as redis
import os
from App.config import settings

REDIS_URL = os.getenv("REDIS_URL", settings.redis_url)

pool = redis.ConnectionPool.from_url(REDIS_URL, decode_responses=True)


async def get_redis():
    client = redis.Redis(connection_pool=pool)
    try:
        yield client
    finally:
        await client.aclose()
