from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Path, Query, status

from app.core.deps import AdminUser, CurrentUser, DbSession
from app.schemas.common import Page
from app.schemas.order import OrderCreate, OrderFilter, OrderRead, OrderStatusUpdate
from app.services import notifications, order_service

# Every route here needs a logged-in user (CurrentUser or AdminUser).
router = APIRouter(prefix="/orders", tags=["orders"])

OrderId = Annotated[int, Path(ge=1)]


def _page(items, total: int, f: OrderFilter) -> Page[OrderRead]:
    return Page[OrderRead](
        items=[OrderRead.model_validate(o) for o in items], total=total, skip=f.skip, limit=f.limit
    )


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
async def place_order(
    db: DbSession, user: CurrentUser, payload: OrderCreate, background: BackgroundTasks
):
    order = await order_service.place_order(db, user, payload)
    # BACKGROUND TASK: runs AFTER the response is sent, so the user doesn't wait ~2s for the email.
    # Only queued if the order succeeded (an exception above means this line never runs).
    # Fine for small fire-and-forget jobs. It runs in the same process with no retries, so for
    # important or heavy work use a real queue (Celery / ARQ / SQS + worker), like BullMQ in Node.
    background.add_task(notifications.send_order_confirmation, user.email, order.id, float(order.total))
    return order


@router.get("", response_model=Page[OrderRead])
async def my_orders(db: DbSession, user: CurrentUser, filters: Annotated[OrderFilter, Query()]):
    items, total = await order_service.list_orders(db, filters, user=user)
    return _page(items, total, filters)


# Declared BEFORE "/{order_id}": routes match top-down, like Express.
@router.get("/all", response_model=Page[OrderRead])
async def all_orders(db: DbSession, _: AdminUser, filters: Annotated[OrderFilter, Query()]):
    items, total = await order_service.list_orders(db, filters)  # no user filter
    return _page(items, total, filters)


@router.get("/{order_id}", response_model=OrderRead)
async def get_order(db: DbSession, user: CurrentUser, order_id: OrderId):
    return await order_service.get_order_for_user(db, order_id, user)


@router.post("/{order_id}/cancel", response_model=OrderRead)
async def cancel_order(db: DbSession, user: CurrentUser, order_id: OrderId):
    return await order_service.cancel_order(db, order_id, user)


@router.patch("/{order_id}/status", response_model=OrderRead)
async def update_status(db: DbSession, _: AdminUser, order_id: OrderId, payload: OrderStatusUpdate):
    return await order_service.update_status(db, order_id, payload.status)
