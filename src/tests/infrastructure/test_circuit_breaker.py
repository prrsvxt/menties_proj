import asyncio

import httpx
import pytest
from uuid import uuid4

from src.exceptions.circuit_breaker import CircuitOpenError
from src.infrastructure.circuit_breaker import CircuitBreaker
from src.infrastructure.user_profile_client import UserProfileClient
from src.schemas.user import UserProfileCreate


@pytest.mark.asyncio
async def test_profile_request_succeeds(user_profile_client):
    user_id = uuid4()
    profile_data = UserProfileCreate(
        display_name='Test profile',
        bio='Profile for circuit breaker test',
    )

    await user_profile_client.create_user_profile(user_id, profile_data)
    profile = await user_profile_client.get_user_profile(user_id)

    assert profile.user_id == user_id
    assert profile.display_name == profile_data.display_name
    assert profile.bio == profile_data.bio


@pytest.mark.asyncio
async def test_retry_on_profile_service_unavailable():
    circuit_breaker = CircuitBreaker(error_threshold=10)
    circuit_breaker.base_delay = 0

    async with httpx.AsyncClient() as client:
        user_profile_client = UserProfileClient(
            'http://127.0.0.1:800/v1/user-profile',
            client,
            circuit_breaker,
        )

        with pytest.raises(httpx.ConnectError):
            await user_profile_client.get_user_profile(uuid4())

    assert circuit_breaker.failure_count == circuit_breaker.max_attempts


@pytest.mark.asyncio
async def test_circuit_opens_after_errors():
    circuit_breaker = CircuitBreaker(
        error_threshold=2,
        open_timeout=30,
    )
    circuit_breaker.base_delay = 0

    async with httpx.AsyncClient() as client:
        user_profile_client = UserProfileClient(
            'http://127.0.0.1:800/v1/user-profile',
            client,
            circuit_breaker,
        )

        with pytest.raises(httpx.ConnectError):
            await user_profile_client.get_user_profile(uuid4())

        assert circuit_breaker.state == 'open'

        with pytest.raises(CircuitOpenError):
            await user_profile_client.get_user_profile(uuid4())


@pytest.mark.asyncio
async def test_half_open_probe_succeeds(user_profile_client):
    circuit_breaker = CircuitBreaker(
        error_threshold=1,
        open_timeout=0.01,
    )
    circuit_breaker.base_delay = 0

    async with httpx.AsyncClient() as client:
        test_user_id = uuid4()
        profile_data = UserProfileCreate(
            display_name='Half open profile',
            bio='Successful probe',
        )
        await user_profile_client.create_user_profile(test_user_id, profile_data)

        profile_client = UserProfileClient(
            'http://127.0.0.1:800/v1/user-profile',
            client,
            circuit_breaker,
        )

        with pytest.raises(httpx.ConnectError):
            await profile_client.get_user_profile(test_user_id)

        profile_client.user_profile_url = user_profile_client.user_profile_url
        await asyncio.sleep(0.02)

        profile = await profile_client.get_user_profile(test_user_id)

        assert profile.user_id == test_user_id
        assert circuit_breaker.state == 'closed'


@pytest.mark.asyncio
async def test_half_open_probe_fails():
    circuit_breaker = CircuitBreaker(
        error_threshold=1,
        open_timeout=0.01,
    )
    circuit_breaker.base_delay = 0

    async with httpx.AsyncClient() as client:
        user_profile_client = UserProfileClient(
            'http://127.0.0.1:800/v1/user-profile',
            client,
            circuit_breaker,
        )

        with pytest.raises(httpx.ConnectError):
            await user_profile_client.get_user_profile(uuid4())

        await asyncio.sleep(0.02)

        with pytest.raises(httpx.ConnectError):
            await user_profile_client.get_user_profile(uuid4())

        assert circuit_breaker.state == 'open'
