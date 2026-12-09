import pytest
import pytest_asyncio
from uuid import uuid4

from src.services.user_service import UserService
from src.infrastructure.unit_of_work import UnitOfWork
from src.repositories.user_repository import UserRepository
from src.mappers.user_mapper import UserMapper
from src.schemas.user import UserCreate, UserProfileCreate, UserUpdate
from src.exceptions.general_errors import NotFoundError


def create_test_user():
    test_id = uuid4().hex

    return UserCreate(
        username=f'test_user_{test_id}',
        email=f'test_{test_id}@example.com',
        user_profile=UserProfileCreate(
            display_name=f'Test user {test_id}',
            bio='Test user profile',
        ),
    )


@pytest_asyncio.fixture(scope='function', loop_scope='function')
async def user_service(session_factory, redis_cache, user_profile_client):
    async with session_factory() as session:
        unit_of_work = UnitOfWork(session)
        repository = UserRepository(session)
        mapper = UserMapper()
        user_service = UserService(unit_of_work, repository, mapper, redis_cache, user_profile_client)

        yield user_service


@pytest.mark.asyncio
async def test_create_user_with_profile(user_service, user_profile_client):
    test_user_create_schema = create_test_user()

    test_user = await user_service.create_user(test_user_create_schema)
    test_user_profile = await user_profile_client.get_user_profile(test_user.id)

    assert test_user.id is not None
    assert test_user.user_profile is not None
    assert test_user.user_profile.user_id == test_user.id
    assert test_user_profile.display_name == test_user_create_schema.user_profile.display_name
    assert test_user_profile.bio == test_user_create_schema.user_profile.bio


@pytest.mark.asyncio
async def test_get_user_with_profile(user_service):
    test_user_create_schema = create_test_user()
    test_user = await user_service.create_user(test_user_create_schema)

    test_user_response = await user_service.get_user_by_id(test_user.id)

    assert test_user_response.id == test_user.id
    assert test_user_response.user_profile is not None
    assert test_user_response.user_profile.user_id == test_user.id
    assert test_user_response.user_profile.display_name == test_user_create_schema.user_profile.display_name


@pytest.mark.asyncio
async def test_get_user_from_cache(user_service, redis_cache):
    test_user_create_schema = create_test_user()
    test_user = await user_service.create_user(test_user_create_schema)

    first_response = await user_service.get_user_by_id(test_user.id)
    second_response = await user_service.get_user_by_id(test_user.id)

    assert first_response == second_response
    assert await redis_cache.get(UserService.user_key(test_user.id)) is not None


@pytest.mark.asyncio
async def test_update_user(user_service):
    test_user_create_schema = create_test_user()
    test_user = await user_service.create_user(test_user_create_schema)

    updated_user = await user_service.update_user(
        test_user.id,
        UserUpdate(username='updated_user'),
    )

    assert updated_user.username == 'updated_user'


@pytest.mark.asyncio
async def test_delete_user(user_service):
    test_user_create_schema = create_test_user()
    test_user = await user_service.create_user(test_user_create_schema)

    await user_service.delete_user(test_user.id)

    with pytest.raises(NotFoundError):
        await user_service.get_user_by_id(test_user.id)


@pytest.mark.asyncio
async def test_user_not_found(user_service):
    with pytest.raises(NotFoundError):
        await user_service.get_user_by_id(uuid4())
