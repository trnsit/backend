from uuid import UUID

from fastapi import APIRouter, HTTPException, Response, Request, BackgroundTasks, Depends

from app.core.dependencies import verify_internal_token

from .models import User
from .service import UserService
from .dependencies import get_user_service, get_current_user
from .cookies import set_refresh_cookie, clear_refresh_cookie, REFRESH_COOKIE_NAME
from .schemas import UserCreate, UserResponse, Token, Login, PasswordSetRequest, ForgotPasswordRequest, ResetPasswordRequest

router = APIRouter(tags=['accounts'])

# Request, Response, and BackgroundTasks objects will be automatically injected by FastAPI to the functions; you just define them!!!

# AUTH ENDPOINTS:
@router.post('/register', response_model=Token)
async def create_user(user: UserCreate, response: Response, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    new_user = await service.create(user)
    access_token, raw_refresh_token = await service.issue_tokens(new_user)

    set_refresh_cookie(response, raw_refresh_token)

    return {'access_token': access_token, 'token_type': 'bearer'}

@router.post('/login', response_model=Token)
async def login(login_data: Login, response: Response, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    user = await service.login(login_data)
    access_token, raw_refresh_token = await service.issue_tokens(user)

    set_refresh_cookie(response, raw_refresh_token)

    return {'access_token': access_token, 'token_type': 'bearer'}

@router.get('/users/me', response_model=UserResponse)
async def profile(current_user: User = Depends(get_current_user)) -> UserResponse:
    return current_user

@router.post('/users/me/password', response_model=UserResponse)
async def set_password(data: PasswordSetRequest, current_user: User = Depends(get_current_user), service: UserService = Depends(get_user_service)) -> UserResponse:
    return await service.set_password(current_user, data)

@router.post('/auth/refresh', response_model=Token)
async def refresh_tokens(request: Request, response: Response, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    raw_refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)

    if not raw_refresh_token:
        raise HTTPException(
            status_code=401,
            detail='Refresh token missing'
        )

    access_token, new_raw_refresh_token = await service.refresh_tokens(raw_refresh_token)

    set_refresh_cookie(response, new_raw_refresh_token)

    return {'access_token': access_token, 'token_type': 'bearer'}

@router.post('/auth/logout', status_code=204)
async def logout(request: Request, service: UserService = Depends(get_user_service)) -> Response:
    raw_refresh_token = request.cookies.get(REFRESH_COOKIE_NAME)

    await service.revoke_tokens(raw_refresh_token)

    response = Response(status_code=204)

    clear_refresh_cookie(response)

    return response

# FORGOT PASSWORD:
@router.post('/auth/forgot-password')
async def forgot_password(data: ForgotPasswordRequest, background_tasks: BackgroundTasks, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    await service.request_password_reset(data.email, background_tasks)

    return {'message': 'If an account exists for that email, a reset link has been sent.'}

@router.post('/auth/reset-password')
async def reset_password(data: ResetPasswordRequest, service: UserService = Depends(get_user_service)) -> dict[str, str]:
    await service.reset_password(data.token, data.new_password)

    return {'message': 'Password reset successfully. Please sign in.'}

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
