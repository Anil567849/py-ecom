from pydantic import BaseModel


# Generic response wrapper (like a TS generic: Page<T>).
# Page[ProductRead] shows up in /docs as its own typed schema.
class Page[T](BaseModel):
    items: list[T]
    total: int  # total rows matching the filters (for "page X of Y" in the UI)
    skip: int
    limit: int
