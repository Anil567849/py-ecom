"""API tests. Run:  uv run pytest -v

Each test gets a fresh, empty test DB (see conftest.py) and only the fixtures it asks for.
"""

import pytest

from app.services import notifications

pytestmark = pytest.mark.anyio  # every test in this file is async


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# ---------- auth ----------
async def test_register_login_me(client):
    r = await client.post(
        "/api/auth/register", json={"email": "New@Test.com", "password": "secret123"}
    )
    assert r.status_code == 201
    assert r.json()["email"] == "new@test.com"  # lowercased
    assert "password" not in r.json() and "hashed_password" not in r.json()

    r = await client.post(
        "/api/auth/login", data={"username": "new@test.com", "password": "secret123"}
    )
    assert r.status_code == 200
    token = r.json()["access_token"]

    r = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["role"] == "customer"


async def test_duplicate_email_is_409(client, customer_headers):
    r = await client.post(
        "/api/auth/register", json={"email": "BUYER@test.com", "password": "secret123"}
    )
    assert r.status_code == 409


async def test_wrong_password_is_401(client, customer_headers):
    r = await client.post(
        "/api/auth/login", data={"username": "buyer@test.com", "password": "wrong-pass"}
    )
    assert r.status_code == 401


# ---------- products ----------
@pytest.mark.parametrize(  # like test.each in Jest: runs once per row
    ("role", "expected"),
    [("anonymous", 401), ("customer", 403), ("admin", 201)],
)
async def test_only_admin_can_create_product(
    client, admin_headers, customer_headers, role, expected
):
    headers = {"anonymous": {}, "customer": customer_headers, "admin": admin_headers}[role]
    r = await client.post("/api/products", json={"name": "Mug", "price": 299}, headers=headers)
    assert r.status_code == expected


async def test_product_validation(client, admin_headers):
    r = await client.post(
        "/api/products", json={"name": "X", "price": -1}, headers=admin_headers
    )
    assert r.status_code == 422
    bad_fields = {e["loc"][-1] for e in r.json()["detail"]}
    assert bad_fields == {"name", "price"}


async def test_list_products_filter_and_pagination(client, admin_headers):
    for name, price in [("Red Shirt", 500), ("Blue Shirt", 700), ("Cap", 200)]:
        await client.post("/api/products", json={"name": name, "price": price}, headers=admin_headers)

    r = await client.get("/api/products", params={"q": "shirt", "sort": "price_asc", "limit": 1})
    body = r.json()
    assert body["total"] == 2
    assert [p["name"] for p in body["items"]] == ["Red Shirt"]


# ---------- orders ----------
async def _create_product(client, admin_headers, stock: int, price: int = 100) -> int:
    r = await client.post(
        "/api/products",
        json={"name": "Widget", "price": price, "stock": stock},
        headers=admin_headers,
    )
    return r.json()["id"]


async def test_place_order_decrements_stock_and_sends_email(
    client, admin_headers, customer_headers, monkeypatch
):
    # Replace the slow fake email with a recorder (like jest.spyOn(...).mockImplementation)
    sent = []

    async def fake_send(email, order_id, total):
        sent.append((email, order_id, total))

    monkeypatch.setattr(notifications, "send_order_confirmation", fake_send)

    pid = await _create_product(client, admin_headers, stock=5, price=150)
    r = await client.post(
        "/api/orders",
        json={"items": [{"product_id": pid, "quantity": 2}]},
        headers=customer_headers,
    )
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["total"] == 300
    assert order["items"][0]["product_name"] == "Widget"

    product = (await client.get(f"/api/products/{pid}")).json()
    assert product["stock"] == 3
    assert sent == [("buyer@test.com", order["id"], 300.0)]  # background task ran


async def test_out_of_stock_rolls_back(client, admin_headers, customer_headers):
    ok = await _create_product(client, admin_headers, stock=5)
    low = await _create_product(client, admin_headers, stock=1)

    r = await client.post(
        "/api/orders",
        json={"items": [{"product_id": ok, "quantity": 2}, {"product_id": low, "quantity": 3}]},
        headers=customer_headers,
    )
    assert r.status_code == 409
    # first line must NOT have been applied: the whole transaction rolled back
    assert (await client.get(f"/api/products/{ok}")).json()["stock"] == 5


async def test_cancel_restores_stock(client, admin_headers, customer_headers):
    pid = await _create_product(client, admin_headers, stock=4)
    order = (
        await client.post(
            "/api/orders",
            json={"items": [{"product_id": pid, "quantity": 4}]},
            headers=customer_headers,
        )
    ).json()

    r = await client.post(f"/api/orders/{order['id']}/cancel", headers=customer_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"
    assert (await client.get(f"/api/products/{pid}")).json()["stock"] == 4


async def test_cannot_see_other_users_orders(client, admin_headers, customer_headers):
    pid = await _create_product(client, admin_headers, stock=1)
    order = (
        await client.post(
            "/api/orders",
            json={"items": [{"product_id": pid, "quantity": 1}]},
            headers=customer_headers,
        )
    ).json()

    await client.post("/api/auth/register", json={"email": "snoop@test.com", "password": "secret123"})
    r = await client.post(
        "/api/auth/login", data={"username": "snoop@test.com", "password": "secret123"}
    )
    snoop = {"Authorization": f"Bearer {r.json()['access_token']}"}

    assert (await client.get(f"/api/orders/{order['id']}", headers=snoop)).status_code == 404
    assert (await client.get(f"/api/orders/{order['id']}", headers=admin_headers)).status_code == 200
