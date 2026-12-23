from datetime import datetime, timezone

from uuid import UUID

from sqlalchemy import select, update  # The SQLAlchemy functions used to execute ORM queries.
from sqlalchemy.ext.asyncio import AsyncSession  # Asynchronous session

from .schemas import UserResponse
from .models import User, UserOAuthToken, RefreshToken, PasswordResetToken

class UserStore:
    def __init__(self, session: AsyncSession):  # Use asynchronous session
        self.session = session

    async def authenticate(self, email: str) -> UserResponse | None:
        # Use the session to execute the ORM query
        result = await self.session.execute(  # The execute method (of the session) executes an SQL Query.
            select(User).where(User.email == email)
        )  # Now, this will have a whole Result object, consisting of rows and columns.

        """ Execute returns a Result object, which will have the columns of whatever we have put into 'select'.
        In this case, we've put the whole User object, so it will have only one column, which is the object itself. """

        return result.scalar_one_or_none()  # Either zero row (value), or just one; return None or the one object, and raise exception if there are more rows.

        # The 'scalar' method, another method, returns the first column of the first row.

        """ The 'text' function represents the string as a proper SQL query instead of a mere string:
            from sqlalchemy import text

            result = db.execute(text('SELECT version()')) """

    async def create(self, email: str, password_hash: str) -> User:
        # AsyncSession.add() expects an SQLAlchemy ORM instance; we cannot directly insert the UserCreate object into the add method. So:
        user_orm = User(
            email=email,
            password_hash=password_hash
        )

        self.session.add(user_orm)  # Put the ORM object into the session, marking it for insertion

        # The 'add' method need not to be awaited because it's not I/O operation, but an in-memeory state manipulation operation.

        await self.session.commit()  # Commit the transaction, so the INSERT actually gets persisted
        await self.session.refresh(user_orm)  # Reload the object from the database, useful for getting database-generated values/defaults

        # The refresh method receives an SQLAlchemy instance, but it returns 'None'; instead it modifies the connected object in memory.

        return user_orm

    async def update_password(self, user: User, password_hash: str) -> User:
        user.password_hash = password_hash

        await self.session.commit()
        await self.session.refresh(user)

        return user

    async def get_oauth_token(self, user_id: UUID, provider: str) -> UserOAuthToken | None:
        result = await self.session.execute(
            select(UserOAuthToken).where(
                UserOAuthToken.user_id == user_id,
                UserOAuthToken.provider == provider
            )
        )

        return result.scalar_one_or_none()

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self.session.execute(
            select(User).where(User.id == user_id)
        )

        return result.scalar_one_or_none()

    async def update_oauth_token(self, oauth_token: UserOAuthToken, access_token: str, expires_at: datetime | None, refresh_token: str | None = None) -> UserOAuthToken:
        oauth_token.access_token = access_token
        oauth_token.expires_at = expires_at

        if refresh_token:
            oauth_token.refresh_token = refresh_token

        await self.session.commit()
        await self.session.refresh(oauth_token)

        return oauth_token

    async def create_refresh_token(self, user_id: UUID, token_hash: str, expires_at: datetime) -> RefreshToken:
        row = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at
        )

        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)

        return row

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        result = await self.session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )

        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token_row: RefreshToken) -> None:
        token_row.revoked_at = datetime.now(timezone.utc)

        await self.session.commit()

    # IN THE CASE OF PASSWORD RESET...
    # Suppose the account is hijacked. We have to revoke "all" the refresh tokens of the user.
    # On normal cases, the user would only have one token at a time, but if the user himself or the attacker
    # log in to the platform through other device, other browser, or incognito, it would create multiple tokens.

    async def revoke_all_refresh_tokens(self, user_id: UUID) -> None:
        await self.session.execute(
            update(RefreshToken).where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None)).values(revoked_at=datetime.now(timezone.utc))
        )

        await self.session.commit()

    async def create_password_reset_token(self, user_id: UUID, token_hash: str, expires_at: datetime) -> PasswordResetToken:
        row = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at
        )

        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)

        return row

    async def get_password_reset_token_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        result = await self.session.execute(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        )

        return result.scalar_one_or_none()

    async def mark_password_reset_token_used(self, token_row: PasswordResetToken) -> None:
        token_row.used_at = datetime.now(timezone.utc)

        await self.session.commit()
