from fastapi import FastAPI

from contextlib import asynccontextmanager

from collections.abc import AsyncIterator

from .config import settings
from .routes import router as intelligence_router
from .rag.seed_data import seed

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    try:
        await seed()

    except Exception as e:
        print(f'Warning: Qdrant auto-seed failed on startup: {e}')

    yield

app = FastAPI(
    title='Transit - Intelligence Service',
    version='1.0.0',
    debug=settings.debug,
    lifespan=lifespan
)

app.include_router(intelligence_router)

@app.get('/health', tags=['health'])
async def health() -> dict[str, str]:
    return {'status': 'healthy', 'service': 'intelligence'}
