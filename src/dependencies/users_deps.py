from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from src.services.user_service import UserService
from src.mappers.user_mapper import UserMapper
from src.infrastructure.redis_cache import RedisCache
from src.dependencies.cache_deps import get_redis
from src.infrastructure.unit_of_work import UnitOfWork
from src.infrastructure.db import get_session
from src.repositories.user_repository import UserRepository
from src.infrastructure.user_profile_client import UserProfileClient


def get_user_mapper() -> UserMapper:
    return UserMapper()

def get_user_unit_of_work(session: AsyncSession = Depends(get_session)) -> UnitOfWork:
    return UnitOfWork(session)

def get_user_repository(session: AsyncSession = Depends(get_session)) -> UserRepository:
    return UserRepository(session)

def get_user_profile_client(request: Request) -> UserProfileClient:
    return request.app.state.user_profile_client

def get_user_service(
    unit_of_work: UnitOfWork = Depends(get_user_unit_of_work),
    repository: UserRepository = Depends(get_user_repository),
    mapper: UserMapper = Depends(get_user_mapper),
    redis: RedisCache = Depends(get_redis),
    user_profile_client = Depends(get_user_profile_client),
) -> UserService:
    return UserService(unit_of_work, repository, mapper, redis, user_profile_client)


GetUserService = Annotated[
    UserService,
    Depends(get_user_service),
]
