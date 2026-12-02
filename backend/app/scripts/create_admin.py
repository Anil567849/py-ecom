"""Create an admin user (or promote an existing user to admin) from the terminal.

    uv run python -m app.scripts.create_admin admin@shop.com "StrongPass123"

Same idea as a `node scripts/seed-admin.js`: it reuses the app's DB session + services, no HTTP.
"""

import asyncio
import sys

from app.core.db import SessionLocal, engine
from app.models.user import UserRole
from app.schemas.user import UserCreate
from app.services import user_service


async def main(email: str, password: str) -> None:
    async with SessionLocal() as db:
        user = await user_service.get_by_email(db, email)
        if user:
            user.role = UserRole.ADMIN
            await db.commit()
            print(f"✅ Promoted existing user {user.email} to admin")
        else:
            data = UserCreate(email=email, password=password)  # same validation as the API
            user = await user_service.create_user(db, data, role=UserRole.ADMIN)
            print(f"✅ Created admin {user.email} (id={user.id})")
    await engine.dispose()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: uv run python -m app.scripts.create_admin <email> <password>")
    asyncio.run(main(sys.argv[1], sys.argv[2]))
