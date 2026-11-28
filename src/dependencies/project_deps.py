from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.mappers.project_mapper import ProjectMapper
from src.services.project_service import ProjectService
from src.infrastructure.redis_cache import RedisCache
from src.dependencies.cache_deps import get_redis
from src.infrastructure.unit_of_work import UnitOfWork 
from src.repositories.project_repository import ProjectRepository
from src.infrastructure.db import get_session


def get_project_mapper() -> ProjectMapper:
    return ProjectMapper()


def get_project_unit_of_work(
        session: AsyncSession = Depends(get_session)
) -> UnitOfWork:
    return UnitOfWork(session)

def get_project_repository(
        session: AsyncSession = Depends(get_session)
) -> ProjectRepository:
    return ProjectRepository(session)

def get_project_service(
        unit_of_work: UnitOfWork = Depends(get_project_unit_of_work),
        repository: ProjectRepository = Depends(get_project_repository),
        mapper: ProjectMapper = Depends(get_project_mapper),
        redis: RedisCache = Depends(get_redis),
) -> ProjectService:
    return ProjectService(unit_of_work, repository, mapper, redis)


GetProjectService = Annotated[
    ProjectService,
    Depends(get_project_service),
]
