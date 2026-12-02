from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.core.deps import DbSession, require_admin
from app.schemas.common import Page
from app.schemas.product import ProductCreate, ProductFilter, ProductRead, ProductUpdate
from app.services import product_service

# Like `const router = express.Router()`; mounted in main.py with app.include_router().
# Routers stay thin: read the input, call the service, shape the output.
router = APIRouter(prefix="/products", tags=["products"])

ProductId = Annotated[int, Path(ge=1)]


# ---------- Public ----------
# GET /api/products?q=shirt&min_price=100&max_price=2000&in_stock=true&sort=price_asc&skip=0&limit=10
# Annotated[ProductFilter, Query()] = all fields of the model become query params.
@router.get("", response_model=Page[ProductRead])
async def list_products(db: DbSession, filters: Annotated[ProductFilter, Query()]):
    items, total = await product_service.list_products(db, filters)
    # response_model converts each Product ORM object into ProductRead (from_attributes=True)
    return Page[ProductRead](
        items=[ProductRead.model_validate(p) for p in items],
        total=total,
        skip=filters.skip,
        limit=filters.limit,
    )


@router.get("/{product_id}", response_model=ProductRead)
async def get_product(db: DbSession, product_id: ProductId):
    return await product_service.get_product(db, product_id)  # ORM object -> ProductRead


# ---------- Admin only ----------
# dependencies=[Depends(require_admin)] runs the check without passing the user into the function
# (use `admin: AdminUser` as an argument instead when you need the user object).
@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
async def create_product(db: DbSession, payload: ProductCreate):
    return await product_service.create_product(db, payload)


@router.patch("/{product_id}", response_model=ProductRead, dependencies=[Depends(require_admin)])
async def update_product(db: DbSession, product_id: ProductId, payload: ProductUpdate):
    return await product_service.update_product(db, product_id, payload)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
async def delete_product(db: DbSession, product_id: ProductId) -> None:
    await product_service.delete_product(db, product_id)
