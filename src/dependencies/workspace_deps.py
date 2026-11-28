from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.mappers.workspace_mapper import WorkspaceMapper
from src.services.workspace_service import WorkspaceService
from src.infrastructure.redis_cache import RedisCache
from src.dependencies.cache_deps import get_redis
from src.infrastructure.unit_of_work import UnitOfWork
from src.infrastructure.db import get_session
from src.repositories.workspace_repository import WorkspaceRepository


def get_workspace_mapper() -> WorkspaceMapper:
    return WorkspaceMapper()

def get_workspace_uow(session: AsyncSession = Depends(get_session)) -> UnitOfWork:
    return UnitOfWork(session)

def get_workspace_repository(session: AsyncSession = Depends(get_session)) -> WorkspaceRepository:
    return WorkspaceRepository(session)


def get_workspace_service(
        unit_of_work: UnitOfWork = Depends(get_workspace_uow),
        repository: WorkspaceRepository = Depends(get_workspace_repository),
        mapper: WorkspaceMapper = Depends(get_workspace_mapper),
        redis: RedisCache = Depends(get_redis),
) -> WorkspaceService:
    return WorkspaceService(unit_of_work, repository, mapper, redis)


GetWorkspaceService = Annotated[
    WorkspaceService,
    Depends(get_workspace_service),
]
