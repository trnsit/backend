from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.security.jwt import create_access_token
from app.core.dependencies import verify_internal_token

from .models import User
from .service import UserService
from .schemas import UserCreate, UserResponse, Token, Login
from .dependencies import get_user_service, get_current_user

router = APIRouter(tags=['accounts'])

# AUTH ENDPOINTS:
@router.post('/register', response_model=Token)
async def create_user(user: UserCreate, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    new_user = await service.create(user)
    access_token = create_access_token(
        data={'sub': new_user.email, 'user_id': str(new_user.id), 'is_active': new_user.is_active}
    )

    return {'access_token': access_token, 'token_type': 'bearer'}

@router.post('/login', response_model=Token)
async def login(login_data: Login, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    user = await service.login(login_data)
    access_token = create_access_token(data={'sub': user.email, 'user_id': str(user.id), 'is_active': user.is_active})

    return {'access_token': access_token, 'token_type': 'bearer'}

@router.get('/users/me', response_model=UserResponse)
async def profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    return current_user

# INTERNAL COMMUNICATION ENDPOINT:
@router.get('/internal/users/{user_id}/tokens/{provider}', dependencies=[Depends(verify_internal_token)])  # Runs the dependency even before someone accessess the endpoint.
async def get_user_auth_token(user_id: UUID, provider: str, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    token = await service.get_oauth_token(user_id, provider)

    if not token:
        raise HTTPException(
            status_code=404,
            detail=f'Token for provider {provider} not found'
        )

    return {'access_token': token}
