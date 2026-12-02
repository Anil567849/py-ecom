"""Product business logic + DB access.

Routers handle HTTP (params, status codes); services handle the work (queries, rules).
Same idea as controller vs. service in a Node/Nest app. Services can be reused by
other routers, background jobs, scripts or tests, with no HTTP involved.
"""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductFilter, ProductSort, ProductUpdate

SORTS = {
    ProductSort.NEWEST: Product.id.desc(),
    ProductSort.PRICE_ASC: Product.price.asc(),
    ProductSort.PRICE_DESC: Product.price.desc(),
    ProductSort.NAME: Product.name.asc(),
}


async def list_products(db: AsyncSession, f: ProductFilter) -> tuple[list[Product], int]:
    # Build the query step by step (like a Knex / Drizzle query builder).
    # Nothing runs until `await db.execute(...)`.
    stmt = select(Product)
    if f.q:
        stmt = stmt.where(Product.name.ilike(f"%{f.q}%"))  # case-insensitive LIKE; params are escaped
    if f.min_price is not None:
        stmt = stmt.where(Product.price >= f.min_price)
    if f.max_price is not None:
        stmt = stmt.where(Product.price <= f.max_price)
    if f.in_stock is not None:
        stmt = stmt.where(Product.stock > 0 if f.in_stock else Product.stock == 0)

    # Same filters, but COUNT(*) instead of rows: SELECT count(*) FROM (<filtered query>)
    total = await db.scalar(select(func.count()).select_from(stmt.subquery()))

    stmt = stmt.order_by(SORTS[f.sort]).offset(f.skip).limit(f.limit)
    # .scalars() unwraps rows to Product objects; .all() gives a list
    products = (await db.scalars(stmt)).all()
    return list(products), total or 0


async def get_product(db: AsyncSession, product_id: int) -> Product:
    # db.get = lookup by primary key (like Model.findById / findUnique({ where: { id } }))
    product = await db.get(Product, product_id)
    if product is None:
        raise NotFoundError("Product", product_id)
    return product


async def create_product(db: AsyncSession, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    db.add(product)  # stage the INSERT (nothing sent yet)
    await db.commit()  # send INSERT + COMMIT
    await db.refresh(product)  # reload DB-generated values (id, created_at)
    return product


async def update_product(db: AsyncSession, product_id: int, data: ProductUpdate) -> Product:
    product = await get_product(db, product_id)
    # Only the fields the client sent; setattr on the ORM object = SQLAlchemy tracks the change
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)
    await db.commit()  # UPDATE products SET <only changed columns> WHERE id = ...
    await db.refresh(product)  # pick up the new updated_at
    return product


async def delete_product(db: AsyncSession, product_id: int) -> None:
    product = await get_product(db, product_id)
    await db.delete(product)
    try:
        await db.commit()
    except IntegrityError:
        # FK order_items.product_id is ON DELETE RESTRICT: Postgres refuses the delete
        await db.rollback()
        raise ConflictError("Product is part of existing orders; set stock=0 instead of deleting")
