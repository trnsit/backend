import httpx
import secrets
import hashlib

from datetime import datetime, timedelta, timezone

from uuid import UUID

from fastapi import HTTPException, BackgroundTasks  # HTTPException - An exception class that FastAPI handles.

from app.security.password import hash_password, verify_password
from app.security.jwt import create_access_token, create_refresh_token, hash_refresh_token

from .config import settings
from .store import UserStore
from .models import User, UserOAuthToken
from .email import send_password_reset_email
from .schemas import UserCreate, UserResponse, Login, PasswordSetRequest

class UserService:
    def __init__(self, user_store: UserStore):
        self.store = user_store

    # Make the method capable of receiving email, and getting the user object by the use of UserService
    async def authenticate(self, email: str) -> UserResponse:
        user = await self.store.authenticate(email.strip().lower())

        if not user:
            raise HTTPException(
                status_code=404,
                detail='User not found'
            )

        return user

    async def login(self, login_data: Login) -> User:
        email = login_data.email.strip().lower()
        user = await self.store.authenticate(email)

        if not user:
            raise HTTPException(
                status_code=401,
                detail='Incorrect email or password'
            )

        if user.password_hash is None:
            raise HTTPException(
                status_code=401,
                detail='This account uses Google/GitHub sign-in. Sign in with OAuth and set a password in Profile.'
            )

        if not verify_password(login_data.password, user.password_hash):
            raise HTTPException(
                status_code=401,
                detail='Incorrect email or password'
            )

        if not user.is_active:
            raise HTTPException(
                status_code=403,
                detail='User account is inactive or disabled'
            )

        return user

    async def create(self, user: UserCreate) -> User:
        email = user.email.strip().lower()

        if await self.store.authenticate(email):
            raise HTTPException(
                status_code=409,
                detail='User already exists'
            )

        password_hash = hash_password(user.password)

        return await self.store.create(
            email=email,
            password_hash=password_hash
        )

    async def set_password(self, user: User, data: PasswordSetRequest) -> User:
        if user.password_hash is not None:
            if not data.current_password or not verify_password(data.current_password, user.password_hash):
                raise HTTPException(
                    status_code=401,
                    detail='Current password is incorrect'
                )

        return await self.store.update_password(user, hash_password(data.new_password))

    async def issue_tokens(self, user: User) -> tuple[str, str]:
        access_token = create_access_token({'sub': user.email, 'user_id': str(user.id), 'is_active': user.is_active})
        raw_refresh_token = create_refresh_token()

        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)

        await self.store.create_refresh_token(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh_token),
            expires_at=expires_at
        )

        return access_token, raw_refresh_token

    async def refresh_tokens(self, raw_refresh_token: str) -> tuple[str, str]:
        token_row = await self.store.get_refresh_token_by_hash(hash_refresh_token(raw_refresh_token))

        now = datetime.now(timezone.utc)

        if not token_row or token_row.revoked_at is not None or token_row.expires_at <= now:
            raise HTTPException(
                status_code=401,
                detail='Invalid or expired refresh token.'
            )

        user = await self.store.get_by_id(token_row.user_id)

        if not user or not user.is_active:
            await self.store.revoke_refresh_token(token_row)

            raise HTTPException(
                status_code=401,
                detail='User account is inactive or no longer exists'
            )

        # Rotate - revoke the used refresh token and issue a fresh pair:
        await self.store.revoke_refresh_token(token_row)

        return await self.issue_tokens(user)

    async def revoke_tokens(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return

        token_row = await self.store.get_refresh_token_by_hash(hash_refresh_token(raw_refresh_token))

        if token_row and not token_row.revoked_at:
            await self.store.revoke_refresh_token(token_row)

    async def get_oauth_token(self, user_id: UUID, provider: str) -> str | None:
        token = await self.store.get_oauth_token(user_id, provider)

        if not token:
            return

        # Refresh proactively if the token is expired or about to in 60s.
        if token.expires_at:
            now = datetime.now(timezone.utc)

            if token.expires_at <= now + timedelta(seconds=60):
                if not token.refresh_token:
                    return

                return await self._refresh_oauth_token(token)

        return token.access_token

    async def _refresh_oauth_token(self, oauth_token: UserOAuthToken) -> str | None:
        async with httpx.AsyncClient() as client:
            if oauth_token.provider == 'google':
                response = await client.post(
                    'https://oauth2.googleapis.com/token',
                    data={
                        'client_id': settings.google_client_id,
                        'client_secret': settings.google_client_secret,
                        'refresh_token': oauth_token.refresh_token,
                        'grant_type': 'refresh_token'
                    }
                )

            elif oauth_token.provider == 'github':
                response = await client.post(
                    'https://github.com/login/oauth/access_token',
                    headers={'Accept': 'application/json'},
                    data={
                        'client_id': settings.github_client_id,
                        'client_secret': settings.github_client_secret,
                        'refresh_token': oauth_token.refresh_token,
                        'grant_type': 'refresh_token'
                    }
                )

            else: return

        if response.status_code != 200:
            return

        data = response.json()
        new_access_token = data.get('access_token')

        if not new_access_token: return

        expires_in = data.get('expires_in')
        new_expires_at = datetime.now(timezone.utc) + timedelta(seconds=int(expires_in)) if expires_in else None

        await self.store.update_oauth_token(
            oauth_token=oauth_token,
            access_token=new_access_token,
            expires_at=new_expires_at,
            refresh_token=data.get('refresh_token')
        )

        return new_access_token

    async def request_password_reset(self, email: str, background_tasks: BackgroundTasks):
        normalized_email = email.strip().lower()
        user = await self.store.authenticate(normalized_email)

        if not user or not user.is_active:
            return

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)

        await self.store.create_password_reset_token(user_id=user.id, token_hash=token_hash, expires_at=expires_at)

        reset_url = f'{settings.frontend_url}/reset-password?token={raw_token}'

        background_tasks.add_task(send_password_reset_email, user.email, reset_url)

    async def reset_password(self, raw_token: str, new_password: str):
        token_hash = hashlib.sha256(raw_token.encode('utf-8')).hexdigest()
        token_row = await self.store.get_password_reset_token_by_hash(token_hash)

        now = datetime.now(timezone.utc)

        if not token_row or token_row.used_at or token_row.expires_at <= now:
            raise HTTPException(
                status_code=400,
                detail='Invalid or expired reset link.'
            )

        user = await self.store.get_by_id(token_row.user_id)

        if not user or not user.is_active:
            raise HTTPException(
                status_code=400,
                detail='Invalid or expired reset link.'
            )

        await self.store.update_password(user, hash_password(new_password))
        await self.store.mark_password_reset_token_used(token_row)
        await self.store.revoke_all_refresh_tokens(user.id)
