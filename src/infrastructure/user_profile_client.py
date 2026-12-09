import httpx
from uuid import UUID

from src.schemas.user import UserProfileResponse, UserProfileCreate
from src.infrastructure.circuit_breaker import CircuitBreaker


class UserProfileClient:
    def __init__(
            self, 
            profile_service_url: str, 
            client: httpx.AsyncClient,
            circuit_breaker: CircuitBreaker,
        ):
        self.user_profile_url = profile_service_url.rstrip('/')
        self.client = client
        self.circuit_breaker = circuit_breaker

    async def get_user_profile(self, user_id: UUID) -> UserProfileResponse:
        user_profile_url = f'{self.user_profile_url}/{user_id}'
        response = await self.circuit_breaker.call(lambda: self.client.get(user_profile_url)) 
        return UserProfileResponse.model_validate(response.json())

    async def create_user_profile(self, user_id: UUID, data: UserProfileCreate) -> UserProfileResponse:
        profile_data = {
            'user_id': str(user_id),
            **data.model_dump(),
        }
        response = await self.circuit_breaker.call(lambda: self.client.post(f'{self.user_profile_url}/', json=profile_data))
        return UserProfileResponse.model_validate(response.json())
