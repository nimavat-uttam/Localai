import logging
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from .database import Base, engine
from .routes import ai, auth, crud, system

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("localai")


@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="LocalAI", version="1.0.0", lifespan=lifespan,
              description="Local AI knowledge and task management. Swagger: /docs, ReDoc: /redoc")


@app.middleware("http")
async def observe(request: Request, call_next):
    rid, start = uuid.uuid4().hex[:8], time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled error id=%s", rid)
        response = JSONResponse({"detail": "Internal server error", "request_id": rid}, 500)
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = rid
    response.headers["X-Process-Time-ms"] = f"{ms:.1f}"
    log.info("id=%s %s %s %s %.1fms", rid, request.method, request.url.path, response.status_code, ms)
    return response


@app.exception_handler(IntegrityError)
async def conflict(_, exc):
    log.warning("integrity error: %s", type(exc.orig).__name__)
    return JSONResponse({"detail": "Duplicate or invalid value"}, 409)


for r in [auth.router, *crud.routers, ai.router, system.router]:
    app.include_router(r)
