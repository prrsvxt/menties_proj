from contextlib import asynccontextmanager
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine
from fastapi import FastAPI
import logging
from redis import asyncio as redis_async
from httpx import AsyncClient

from src.config import Settings
from src.infrastructure.redis_cache import RedisCache
from src.infrastructure.db import create_session_factory, create_engine
from src.infrastructure.user_profile_client import UserProfileClient
from src.infrastructure.circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    engine: AsyncEngine | None = None
    redis_cache: RedisCache | None = None

    try:
        settings = Settings()
        engine = create_engine(settings.postgres_url)
        session_factory = create_session_factory(engine)

        async with engine.connect() as connection:
            await connection.execute(text('SELECT 1'))

        redis_cache = RedisCache(
            redis_async.from_url(settings.redis_url),
            settings.cache_ttl,
        )
        
        ping = await redis_cache.ping()

        if not ping:
            raise Exception

        circuit_breaker = CircuitBreaker()

        async_client = AsyncClient()
        user_profile_client = UserProfileClient(settings.profile_service_url, async_client, circuit_breaker)

        app.state.user_profile_client = user_profile_client
        app.state.redis = redis_cache
        app.state.settings = settings
        app.state.engine = engine
        app.state.session_factory = session_factory
        logger.info('Application startup completed; database connection established')
    except Exception:
        logger.exception('Application startup failed')
        if redis_cache is not None:
            await redis_cache.close()
        if engine is not None:
            await engine.dispose()
        raise

    try:
        yield
    finally:
        await async_client.aclose()
        await engine.dispose()
        await redis_cache.close()
        logger.info('Database engine disposed')
