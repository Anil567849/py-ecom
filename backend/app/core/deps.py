from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import decode_access_token
from app.models.user import User, UserRole

# Reusable dependency type aliases. Instead of writing
#     db: Annotated[AsyncSession, Depends(get_db)]
# in every route, write
#     db: DbSession
DbSession = Annotated[AsyncSession, Depends(get_db)]

# Reads "Authorization: Bearer <token>" from the request (returns 401 if missing).
# tokenUrl tells Swagger where to log in, which makes the "Authorize" button in /docs work.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ---------- Auth dependencies: a chain, each one builds on the previous ----------
# Like Express: app.get("/me", authMiddleware, adminMiddleware, handler)
# but typed, composable, and shown in /docs (protected routes get a lock icon).


async def get_current_user(
    db: DbSession, token: Annotated[str, Depends(oauth2_scheme)]
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},  # HTTP standard for 401 with bearer auth
    )
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_error

    # Load the user on every request (not only trusting the token), so a deleted or
    # deactivated user is locked out immediately, even with a still-valid token.
    user = await db.get(User, user_id)
    if user is None:
        raise credentials_error
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is disabled")
    return user


async def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin access required")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
