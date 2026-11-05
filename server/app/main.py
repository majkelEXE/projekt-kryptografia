"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from server.app.core.database import SessionLocal, init_db
from server.app.routers import auth, groups, sign_requests, users, ws
from server.app.core.seed import seed_users


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    with SessionLocal() as db:
        seed_users(db)
    yield


app = FastAPI(title="SSS Group Signing Server", version="0.1.0", lifespan=lifespan)

for module in (auth, users, groups, sign_requests, ws):
    app.include_router(module.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
