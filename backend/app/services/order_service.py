"""Order business logic. The interesting parts: transactions, row locks, eager loading."""

from collections import Counter
from decimal import Decimal

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.order import Order, OrderItem, OrderStatus
from app.models.product import Product
from app.models.user import User, UserRole
from app.schemas.order import OrderCreate, OrderFilter

# EAGER LOADING: load order.items and each item.product in the same go.
# selectinload = 1 extra query per relationship: SELECT ... FROM order_items WHERE order_id IN (...)
# (like Prisma `include: { items: { include: { product: true } } }` / Mongoose .populate()).
# Without it, async SQLAlchemy raises when you touch order.items (no lazy loading in async).
WITH_ITEMS = selectinload(Order.items).selectinload(OrderItem.product)


async def place_order(db: AsyncSession, user: User, data: OrderCreate) -> Order:
    """Create an order and decrement stock, all-or-nothing (one DB transaction).

    The session is already inside a transaction (it started when get_current_user loaded
    the user). Everything below either all gets committed, or, if anything raises, nothing
    does: the session is rolled back when the request ends (get_db closes it).
    """
    # Same product listed twice? Merge: [{1, qty 2}, {1, qty 1}] -> {1: 3}
    wanted: Counter[int] = Counter()
    for item in data.items:
        wanted[item.product_id] += item.quantity

    # SELECT ... FOR UPDATE: lock these product rows until we commit.
    # Two people buying the last item at the same moment: the 2nd waits here until the
    # 1st commits, then sees the updated stock. Without the lock, both would read stock=1
    # and both orders would succeed (overselling).
    # order_by(id) = always lock in the same order, so two orders can't deadlock each other.
    stmt = select(Product).where(Product.id.in_(wanted)).order_by(Product.id).with_for_update()
    products = {p.id: p for p in (await db.scalars(stmt)).all()}

    order = Order(user_id=user.id, status=OrderStatus.PENDING)
    total = Decimal("0")
    for product_id, qty in wanted.items():
        product = products.get(product_id)
        if product is None:
            raise NotFoundError("Product", product_id)
        if product.stock < qty:
            raise ConflictError(
                f"Not enough stock for '{product.name}': available {product.stock}, requested {qty}"
            )
        product.stock -= qty  # tracked by the session -> UPDATE products SET stock=... on commit
        # snapshot the price now; later price changes must not alter this order
        order.items.append(OrderItem(product=product, quantity=qty, unit_price=product.price))
        total += product.price * qty

    order.total = total
    db.add(order)  # cascade: the items are inserted with it
    await db.commit()  # one COMMIT: order + items + all stock updates, or none of them
    return await _get_with_items(db, order.id)


async def list_orders(
    db: AsyncSession, f: OrderFilter, user: User | None = None
) -> tuple[list[Order], int]:
    """user=None -> all orders (admin). user=X -> only X's orders."""
    stmt = select(Order)
    if user is not None:
        stmt = stmt.where(Order.user_id == user.id)
    if f.status is not None:
        stmt = stmt.where(Order.status == f.status)

    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))
    stmt = stmt.options(WITH_ITEMS).order_by(Order.id.desc()).offset(f.skip).limit(f.limit)
    return list((await db.scalars(stmt)).all()), total or 0


async def get_order_for_user(db: AsyncSession, order_id: int, user: User) -> Order:
    """Owner or admin. Someone else's order returns 404 (not 403), so order ids can't be probed."""
    stmt = _with_items(select(Order).where(Order.id == order_id))
    if user.role != UserRole.ADMIN:
        stmt = stmt.where(Order.user_id == user.id)
    order = await db.scalar(stmt)
    if order is None:
        raise NotFoundError("Order", order_id)
    return order


async def cancel_order(db: AsyncSession, order_id: int, user: User) -> Order:
    """Only PENDING orders can be cancelled; stock goes back (same transaction rules)."""
    order = await get_order_for_user(db, order_id, user)
    if order.status != OrderStatus.PENDING:
        raise ConflictError(f"Only pending orders can be cancelled (this one is {order.status})")

    # lock the products again while we put the stock back
    ids = [item.product_id for item in order.items]
    await db.scalars(select(Product).where(Product.id.in_(ids)).order_by(Product.id).with_for_update())
    for item in order.items:
        item.product.stock += item.quantity
    order.status = OrderStatus.CANCELLED
    await db.commit()
    return await _get_with_items(db, order.id)


async def update_status(db: AsyncSession, order_id: int, status: OrderStatus) -> Order:
    order = await _get_with_items(db, order_id)
    allowed = {OrderStatus.PENDING: OrderStatus.PAID, OrderStatus.PAID: OrderStatus.SHIPPED}
    if allowed.get(order.status) != status:
        raise ConflictError(f"Cannot change status from {order.status} to {status}")
    order.status = status
    await db.commit()
    return order


# ---------- helpers ----------
def _with_items(stmt: Select) -> Select:
    return stmt.options(WITH_ITEMS)


async def _get_with_items(db: AsyncSession, order_id: int) -> Order:
    # populate_existing: refresh objects already in the session with fresh DB values
    stmt = _with_items(select(Order).where(Order.id == order_id)).execution_options(
        populate_existing=True
    )
    order = await db.scalar(stmt)
    if order is None:
        raise NotFoundError("Order", order_id)
    return order
