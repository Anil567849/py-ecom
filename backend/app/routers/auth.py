from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.rate_limit import limiter
from app.core.security import create_access_token
from app.schemas.auth import Token
from app.schemas.user import UserCreate, UserRead
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


# @limiter.limit(...) must sit BELOW the @router decorator, and slowapi needs the
# `request` (to find the client IP) and `response` (to add X-RateLimit-* headers) args.
@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.rate_limit_register)
async def register(request: Request, response: Response, db: DbSession, payload: UserCreate):
    # Always registers a customer. Admins are created with: uv run python -m app.scripts.create_admin
    return await user_service.create_user(db, payload)


# OAuth2 password flow: the body is FORM data (application/x-www-form-urlencoded),
# not JSON, with fields `username` + `password`. We put the email in `username`.
# Required by the OAuth2 spec, and it's what makes Swagger's "Authorize" button work.
# From Next.js: fetch(url, { method: "POST", body: new URLSearchParams({ username, password }) })
@router.post("/login", response_model=Token)
@limiter.limit(settings.rate_limit_login)  # 5/minute per IP: slows down password guessing
async def login(
    request: Request,
    response: Response,
    db: DbSession,
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
):
    user = await user_service.authenticate(db, form.username, form.password)
    if user is None:
        # Same message for "no such email" and "wrong password": don't reveal which emails exist
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account is disabled")

    # role in the token is only a UI hint for the frontend; the server always re-checks the DB
    token = create_access_token(user.id, extra={"role": user.role.value})
    return Token(access_token=token)


@router.get("/me", response_model=UserRead)
async def me(user: CurrentUser):
    # CurrentUser already did all the work: read token -> verify -> load user
    return user
