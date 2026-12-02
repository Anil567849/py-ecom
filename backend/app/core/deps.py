from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db

# Reusable dependency type aliases. Instead of writing
#     db: Annotated[AsyncSession, Depends(get_db)]
# in every route, write
#     db: DbSession
# Step 6 adds CurrentUser / AdminUser here the same way.
DbSession = Annotated[AsyncSession, Depends(get_db)]
