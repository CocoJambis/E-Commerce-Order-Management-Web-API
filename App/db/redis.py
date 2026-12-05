import redis.asyncio as redis
import os
from pydantic import BaseModel


REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

pool = redis.ConnectionPool.from_url(REDIS_URL, decode_responses=True)


async def get_redis():
    client = redis.Redis(connection_pool=pool)
    try:
        yield client
    finally:
        await client.aclose()


# Aggiorna singolo item in cache
async def upsert_in_cache(
    r: redis.Redis,
    item_id: int | str,
    item: BaseModel,
    key: str = "articoli",
    ttl: int | None = 300,
) -> None:

    if await r.exists(key):
        await r.hset(key, str(item_id), item.model_dump_json())
        if ttl is not None:
            await r.expire(key, ttl)


# Clear all cache
async def clear_cache(r: redis.Redis, key: str = "articoli") -> int:
    return await r.delete(key)


# Rimuovi singolo articolo from cache
async def remove_from_cache(
    r: redis.Redis, item_id: int | str, key: str = "articoli"
) -> int:
    return await r.hdel(key, str(item_id))
