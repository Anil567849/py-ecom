from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.core.exceptions import NotFoundError
from app.schemas.product import ProductCreate, ProductRead, ProductUpdate

# Like `const router = express.Router()`; mounted in main.py with app.include_router().
# `prefix` applies to every route here; `tags` groups them in /docs.
router = APIRouter(prefix="/products", tags=["products"])

# Temporary in-memory "DB". Replaced with Postgres in step 3.
_db: dict[int, ProductRead] = {}
_next_id = 1


# ---------- LIST: query params ----------
# Any function arg that isn't a path param or a Pydantic model becomes a QUERY param.
# GET /products?q=shirt&min_price=100&skip=0&limit=10
@router.get("", response_model=list[ProductRead])
async def list_products(
    q: str | None = None,  # optional ?q=
    min_price: Annotated[float | None, Query(ge=0)] = None,  # validated query param
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
):
    items = list(_db.values())
    if q:
        items = [p for p in items if q.lower() in p.name.lower()]
    if min_price is not None:
        items = [p for p in items if p.price >= min_price]
    return items[skip : skip + limit]


# ---------- GET ONE: path param ----------
# `{product_id}` in the path maps to the arg of the same name; `int` makes FastAPI
# convert and validate it (GET /products/abc gives 422 automatically).
@router.get("/{product_id}", response_model=ProductRead)
async def get_product(product_id: Annotated[int, Path(ge=1)]):
    product = _db.get(product_id)
    if not product:
        # Option A: built-in HTTPException (like res.status(404).json(...))
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


# ---------- CREATE: request body ----------
# An arg typed as a Pydantic model is read from the JSON BODY and validated.
# Invalid body returns 422 with field-level errors, no manual validation needed.
@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
async def create_product(payload: ProductCreate):
    global _next_id
    product = ProductRead(id=_next_id, **payload.model_dump())
    _db[_next_id] = product
    _next_id += 1
    return product


# ---------- UPDATE: path + body together ----------
@router.patch("/{product_id}", response_model=ProductRead)
async def update_product(product_id: int, payload: ProductUpdate):
    product = _db.get(product_id)
    if not product:
        # Option B: custom exception handled globally (see core/exceptions.py)
        raise NotFoundError("Product", product_id)
    # exclude_unset=True keeps only the fields the client actually sent
    changes = payload.model_dump(exclude_unset=True)
    updated = product.model_copy(update=changes)
    _db[product_id] = updated
    return updated


# ---------- DELETE: 204 no content ----------
@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(product_id: int) -> None:
    if _db.pop(product_id, None) is None:
        raise NotFoundError("Product", product_id)
