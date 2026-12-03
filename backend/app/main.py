import logging
import time
import uuid
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.analysis import router as analysis_router
from app.api.auth import router as auth_router
from app.api.intelligence import router as intelligence_router
from app.api.learning import router as learning_router
from app.api.map import router as map_router
from app.api.repositories import router as repositories_router
from app.api.trace import router as trace_router
from app.api.uploads import router as uploads_router
from app.config import settings
from app.database import Base, SessionLocal, engine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("atlas")

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_correlation_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    logger.info("%s %s %s (%sms) [%s]", request.method, request.url.path, response.status_code, duration_ms, request_id)
    return response


app.include_router(repositories_router)
app.include_router(uploads_router)
app.include_router(analysis_router)
app.include_router(intelligence_router)
app.include_router(map_router)
app.include_router(trace_router)
app.include_router(learning_router)
app.include_router(auth_router)


@app.get("/api/health")
def health_check():
    db_ok = False
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            db_ok = True
    except Exception as exc:
        logger.error("Database health check failed: %s", exc)

    return {
        "status": "ok" if db_ok else "degraded",
        "service": "atlas-platform",
        "database": "connected" if db_ok else "unreachable",
    }
