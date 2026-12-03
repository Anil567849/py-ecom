# py-ecom: FastAPI Learning Checklist

## Tech Stack

| Layer | Tech | Node/MERN equivalent |
|---|---|---|
| Package manager | **uv** | npm / pnpm |
| Web framework | **FastAPI** | Express |
| Server | **uvicorn** | node / nodemon |
| Validation / DTOs | **Pydantic v2** | Zod / Joi |
| Settings / env | **pydantic-settings** | dotenv |
| ORM | **SQLAlchemy 2.0 (async)** + **asyncpg** | Prisma / Sequelize |
| Migrations | **Alembic** | Prisma migrate / knex migrations |
| DB | **Postgres** (Docker) | same |
| Auth | **JWT (PyJWT)** + **pwdlib (argon2)** for password hashing | jsonwebtoken + bcrypt |
| Rate limit | **slowapi** | express-rate-limit |
| Tests | **pytest** + **httpx** | jest + supertest |
| Frontend | **Next.js** (App Router, TS) | same |

## Project Setup (reference)

```bash
# backend
mkdir backend && cd backend
uv init --app                      # like npm init
uv add "fastapi[standard]" sqlalchemy asyncpg alembic pydantic-settings pyjwt pwdlib[argon2] slowapi
uv add --dev pytest httpx          # like npm i -D
uv run uvicorn app.main:app --reload   # like nodemon (or: uv run fastapi dev app/main.py)

# db
docker compose up -d               # postgres from docker-compose.yml

# frontend
npx create-next-app@latest frontend --ts --app
```

Folder layout:
```
py-ecom/
├── docker-compose.yml
├── backend/
│   ├── pyproject.toml          # like package.json
│   ├── alembic/
│   └── app/
│       ├── main.py             # app entry (like server.js)
│       ├── core/               # config, security, db session
│       ├── models/             # SQLAlchemy tables
│       ├── schemas/            # Pydantic request/response
│       ├── routers/            # route files (like express.Router)
│       └── middleware/
└── frontend/                   # Next.js
```

---

## Checklist

### 1. Project setup
- [x] `uv init` backend, add deps
- [x] `docker-compose.yml` with Postgres (+ optional pgAdmin)
- [x] `.env` + `core/config.py` (pydantic-settings)
- [x] `main.py` with `GET /health`, run with uvicorn `--reload`
- [x] Explore auto docs at `/docs` (Swagger) and `/redoc`

### 2. Routing basics (no DB yet)
- [x] `APIRouter` + `include_router` with prefix
- [x] Path params, query params, request body (Pydantic model)
- [x] Response models + status codes
- [x] `HTTPException` + custom exception handler

### 3. Database connection
- [x] Async SQLAlchemy engine + session (`core/db.py`)
- [x] `get_db` dependency (`Depends`) — FastAPI's DI system
- [x] Alembic init (first migration in step 4)

### 4. Models & schemas
- [x] `User`, `Product`, `Order`, `OrderItem` tables
- [x] Pydantic schemas: Create / Update / Read per model
- [x] First migration (autogenerate) → check tables in Postgres

### 5. Product CRUD
- [x] `POST/GET/GET:id/PATCH/DELETE /products`
- [x] Pagination + filter (query params)
- [x] Service layer vs. router (keep routes thin)

### 6. Auth
- [x] Register — hash password (argon2)
- [x] Login — issue JWT (`OAuth2PasswordBearer` so Swagger "Authorize" works)
- [x] `get_current_user` dependency
- [x] Protect routes; role check (`admin` only for product create/update/delete)
- [x] `GET /me`

### 7. Middleware
- [x] CORS middleware (for Next.js on :3000)
- [x] Custom middleware: request logging + timing header
- [x] Middleware vs. Dependencies — when to use which

### 8. Rate limiting
- [x] slowapi setup + global limit
- [x] Stricter limit on `/auth/login`
- [x] 429 handler

### 9. Cart & Orders
- [x] Place order (user's own), DB transaction, stock decrement
- [x] List my orders; admin lists all
- [x] Relationships + eager loading (`selectinload`)

### 10. Extras (small)
- [x] `BackgroundTasks` (e.g. fake "order email")
- [x] One pytest file with `httpx.AsyncClient`
- [x] Dockerfile for backend + add to compose

### 11. Frontend (Next.js)
- [x] Create app, API base URL in `.env.local`
- [x] Login / Register pages (store JWT)
- [x] Products list + detail
- [x] Cart (client state) → checkout calls `/orders`
- [x] My orders page
- [x] Simple admin page: create product
