from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.health import router as health_router
from backend.app.api.routes import router as dejaops_router
from backend.app.config import get_settings
from backend.app.data.repository import DataRepository
from backend.app.errors import DejaOpsError
from backend.app.llm.groq_client import ResilientGroqClient
from backend.app.logging import configure_logging, get_logger
from backend.app.memory.hindsight_service import HindsightService
from backend.app.services.incident_service import IncidentService

settings = get_settings()
configure_logging(settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("dejaops_startup", env=settings.app_env, bank_id=settings.hindsight_bank_id)
    hindsight = HindsightService(settings=settings)
    llm = ResilientGroqClient(settings=settings)
    repo = DataRepository(data_dir=settings.data_dir)
    app.state.hindsight = hindsight
    app.state.llm = llm
    app.state.repo = repo
    app.state.incident_service = IncidentService(hindsight=hindsight, llm=llm, repo=repo)
    yield
    await hindsight.close()
    await llm.close()
    logger.info("dejaops_shutdown")


app = FastAPI(
    title="DéjàOps API",
    description="On-call SRE agent with persistent Hindsight memory for Northwind Pay",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(DejaOpsError)
async def dejaops_error_handler(request: Request, exc: DejaOpsError) -> JSONResponse:
    logger.warning("domain_error", code=exc.code, message=exc.message, path=str(request.url))
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


app.include_router(health_router)
app.include_router(dejaops_router)
