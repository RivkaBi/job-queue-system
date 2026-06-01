from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from app.api.jobs import router as jobs_router
from app.db.models import Base
from app.db.session import engine



@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


app = FastAPI(
    title="Job Queue System",
    lifespan=lifespan,
)

app.include_router(jobs_router)
app.include_router(health_router)

@app.get("/")
async def root():
    return {"status": "ok"}


@app.get("/db-check")
async def db_check():
    return {"database": str(engine.url)}