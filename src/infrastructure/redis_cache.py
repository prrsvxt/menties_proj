from redis import asyncio as redis
from redis import RedisError
import logging


logger = logging.getLogger(__name__)

class RedisCache:

    def __init__(self, redis_client: redis.Redis, ttl: int):
        self.redis_client = redis_client
        self.ttl = ttl

    async def get(self, key: str) -> str | None:
        try:
            response = await self.redis_client.get(key)
            if response is not None: 
                response = response.decode()
            return response
        except RedisError:
            logger.exception(f'Redis error occured at {__name__}, method: redis.get')
            return None

    async def set(
            self,
            key: str,
            value: str,
            nx: bool = False,
            use_ttl: bool = True,
    ) -> bool | None:
        try:
            ttl = self.ttl if use_ttl else None
            return await self.redis_client.set(key, value, ex=ttl, nx=nx)
        except RedisError:
            logger.exception(f'Redis error occured at {__name__}, method: redis.set')
            return None

    async def incr(self, key: str) -> int | None:
        try:
            return await self.redis_client.incr(key)
        except RedisError:
            logger.exception(f'Redis error occured at {__name__}, method: redis.incr')
            return None

    async def delete(self, keys: list[str]) -> None:
        try:
            await self.redis_client.delete(*keys)
        except RedisError:
            logger.exception(f'Redis error occured at {__name__}, method: redis.delete')

    async def ping(self) -> bool:
        return await self.redis_client.ping()

    async def close(self) -> None:
        await self.redis_client.aclose()

    async def get_list_version(self, key: str) -> str | None:
        version = await self.get(key)
        if version:
            return version

        created = await self.set(key, '1', nx=True, use_ttl=False)
        if created is None:
            return None

        return await self.get(key)


    
