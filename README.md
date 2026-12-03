# py-ecom: FastAPI + Next.js mini e-commerce

A small full-stack shop built to **learn FastAPI coming from Node/Express**: auth, CRUD, middleware, rate limiting, DB transactions and tests. Each concept is added in its own commit. The backend is Python (FastAPI + SQLAlchemy + Postgres); the frontend is Next.js + shadcn/ui + React Query.

| Products | Cart | Admin |
|---|---|---|
| ![Products](docs/screenshots/products.png) | ![Cart](docs/screenshots/cart.png) | ![Admin](docs/screenshots/admin.png) |

---

## What it does

- **Customers:** browse products (search, sort, paginate), add to cart, register/login, place orders, cancel pending orders
- **Admins:** create products, see all orders, move orders `pending → paid → shipped`
- **Backend features:**
  - JWT auth with argon2 password hashing, plus role checks for admins
  - Per-IP rate limiting (stricter on login)
  - Request-ID, timing and logging middleware
  - Orders placed in a single DB transaction with row locks (`SELECT … FOR UPDATE`), so stock can't be oversold
  - Background tasks (a fake order email)
  - A pytest suite that runs against a separate test database

## Tech stack

| Layer | Tech | Node/MERN equivalent |
|---|---|---|
| Package manager | [uv](https://docs.astral.sh/uv/) | npm / pnpm |
| Web framework | [FastAPI](https://fastapi.tiangolo.com/) | Express |
| Server | uvicorn | node / nodemon |
| Validation | Pydantic v2 | Zod |
| Config | pydantic-settings | dotenv |
| ORM | SQLAlchemy 2.0 (async) + asyncpg | Prisma / Drizzle |
| Migrations | Alembic | prisma migrate |
| Database | PostgreSQL 17 (Docker) + Adminer UI | same + drizzle studio |
| Auth | PyJWT + pwdlib (argon2) | jsonwebtoken + bcrypt |
| Rate limiting | slowapi + limits | express-rate-limit |
| Tests | pytest + httpx | Jest + supertest |
| Frontend | Next.js 16 (App Router), shadcn/ui, Tailwind 4 | |
| Data fetching | TanStack React Query | |

## Project structure

```
py-ecom/
├── docker-compose.yml        # postgres + adminer (+ api with --profile full)
├── PLAN.md                   # the step-by-step learning checklist
├── backend/
│   ├── pyproject.toml        # deps (like package.json), managed by uv
│   ├── alembic/              # DB migrations
│   ├── app/
│   │   ├── main.py           # app setup: middleware, routers, lifespan
│   │   ├── core/             # config, db session, security (JWT), deps (auth), rate limit, errors
│   │   ├── models/           # SQLAlchemy tables: User, Product, Order, OrderItem
│   │   ├── schemas/          # Pydantic request/response models
│   │   ├── services/         # business logic + queries
│   │   ├── routers/          # auth, products, orders (like express.Router)
│   │   ├── middleware/       # request context (id/timing/logs), global rate limit
│   │   └── scripts/          # create_admin
│   ├── tests/                # pytest (uses its own ecom_test database)
│   └── Dockerfile
└── frontend/
    └── src/
        ├── app/              # pages: /, /products/[id], /cart, /orders, /admin, /login, /register
        ├── components/       # navbar, product views, order card, shadcn ui/
        └── lib/              # api client, React Query hooks, cart + token stores
```

## Getting started

**Prerequisites:** [Docker Desktop](https://www.docker.com/products/docker-desktop/), [uv](https://docs.astral.sh/uv/getting-started/installation/) and Node.js 22+.

### 1. Start Postgres and Adminer
```bash
docker compose up -d
```

### 2. Backend (FastAPI)
```bash
cd backend
cp .env.example .env               # then set JWT_SECRET (command is in the file)
uv sync                            # install deps into .venv (like npm install)
uv run alembic upgrade head        # create tables
uv run python -m app.scripts.create_admin admin@shop.com "AdminPass123"
uv run uvicorn app.main:app --reload --port 8000
```
API docs: **http://localhost:8000/docs**. Use the **Authorize 🔒** button there to log in.

### 3. Frontend (Next.js)
```bash
cd frontend
cp .env.example .env.local         # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev
```
Shop: **http://localhost:3000**

| Service | URL |
|---|---|
| Shop (Next.js) | http://localhost:3000 |
| API + Swagger docs | http://localhost:8000/docs |
| Adminer (DB UI) | http://localhost:8080 (System: PostgreSQL, Server: `db`, user/password/db: `ecom`) |

## Useful commands

```bash
# backend/
uv run pytest -v                                        # run tests (creates ecom_test DB)
uv run alembic revision --autogenerate -m "message"     # new migration from model changes
uv run alembic upgrade head                             # apply migrations
uv run alembic downgrade -1                             # undo last migration
uv add <package>                                        # add a dependency

# repo root: run the API in Docker too (http://localhost:8001)
docker compose --profile full up -d --build
```

## API overview

| Method | Path | Access |
|---|---|---|
| `POST` | `/api/auth/register` | public (rate limited) |
| `POST` | `/api/auth/login` | public, OAuth2 form (5/min per IP) |
| `GET` | `/api/auth/me` | logged in |
| `GET` | `/api/products?q=&min_price=&max_price=&in_stock=&sort=&skip=&limit=` | public |
| `GET` | `/api/products/{id}` | public |
| `POST` / `PATCH` / `DELETE` | `/api/products[/{id}]` | admin |
| `POST` | `/api/orders` | logged in |
| `GET` | `/api/orders` | logged in (own orders) |
| `GET` | `/api/orders/all` | admin |
| `GET` | `/api/orders/{id}` | owner or admin |
| `POST` | `/api/orders/{id}/cancel` | owner or admin (pending only, restores stock) |
| `PATCH` | `/api/orders/{id}/status` | admin |

## Learning path

Each step is one commit; run `git log --reverse` to follow along:

1. **Project setup**: uv, FastAPI app, pydantic-settings, Postgres in Docker
2. **Routing basics**: routers, path/query/body params, response models, exception handlers
3. **Database connection**: async SQLAlchemy engine/session, `Depends(get_db)`, Alembic
4. **Models and schemas**: tables, relationships, Pydantic schemas, first migration
5. **Product CRUD**: service layer, filters/sort/pagination, `Page[T]`
6. **Auth**: argon2, JWT, `get_current_user` → `require_admin` dependency chain
7. **Middleware**: CORS, GZip, request ID/timing/logging, 500 catch-all
8. **Rate limiting**: global per-IP limit + stricter per-route limits
9. **Orders**: transactions, `SELECT … FOR UPDATE`, eager loading with `selectinload`
10. **Extras**: BackgroundTasks, pytest suite, Dockerfile
11. **Frontend**: Next.js + shadcn/ui + React Query

## Notes

- The JWT is stored in `localStorage` to keep the learning project simple. In production, prefer an httpOnly cookie.
- Rate-limit counters are kept in memory. With several servers or workers, use Redis (`RATE_LIMIT_STORAGE=redis://...`).
- `BackgroundTasks` suit small fire-and-forget jobs. For important work, use a real queue (Celery, ARQ, SQS).
