from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.core.security import DUMMY_HASH, hash_password, verify_password
from app.models.user import User, UserRole
from app.schemas.user import UserCreate


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    return await db.scalar(select(User).where(User.email == email.lower()))


async def create_user(db: AsyncSession, data: UserCreate, role: UserRole = UserRole.CUSTOMER) -> User:
    user = User(
        email=data.email.lower(),
        hashed_password=hash_password(data.password),  # never store the plain password
        full_name=data.full_name,
        role=role,
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        # The UNIQUE index on email is the real guard; checking first and then inserting
        # would still race when two requests arrive at the same time.
        await db.rollback()
        raise ConflictError("Email is already registered")
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
    """Return the user if the email + password are correct, otherwise None."""
    user = await get_by_email(db, email)
    if user is None:
        verify_password(password, DUMMY_HASH)  # same timing whether or not the email exists
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
