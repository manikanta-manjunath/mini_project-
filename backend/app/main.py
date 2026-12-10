"""FastAPI application for lithium-ion battery leaching recovery prediction.

Implements the contract defined in:
- documentation/05-deployment/web-integration/backend.md
- documentation/05-deployment/web-integration/backend-work-brief.md
"""

from __future__ import annotations

import csv
import io
import json
import logging
import secrets
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal, get_args

from fastapi import (
    Depends,
    FastAPI,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from starlette.types import ASGIApp, Receive, Scope, Send

from .batch_csv import csv_features, read_leaching_csv
from .database import (
    SessionLocal,
    get_db,
    get_prediction_by_id,
    list_predictions,
    save_prediction,
    save_predictions_batch,
    sync_model_versions,
)
from .predictor import model_registry
from .schemas import (
    BatchItemResult,
    BatchPredictionRequest,
    BatchPredictionResponse,
    CsvBatchPredictionResponse,
    CsvPredictionRow,
    ErrorResponse,
    LivenessResponse,
    ModelManifestSchema,
    ModelPublicSchema,
    PredictionRecordSchema,
    PredictionRequest,
    PredictionResponse,
    ReadinessResponse,
    TargetMetal,
)
from .settings import settings

BATCH_PATH = f"{settings.api_prefix}/predictions/batch"
CSV_UPLOAD_PATH = f"{BATCH_PATH}/csv"
CSV_TEMPLATE_PATH = f"{BATCH_PATH}/csv-template"

# Request tracking context
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    """Logging filter to inject request_id into every log entry."""

    def filter(self, record):
        record.request_id = request_id_ctx.get("-")
        return True


class JsonLogFormatter(logging.Formatter):
    """Render application logs as JSON and promote request event fields."""

    def format(self, record):
        message = record.getMessage()
        try:
            event = json.loads(message)
        except (TypeError, ValueError):
            event = None
        if isinstance(event, dict) and event.get("event") == "request_completed":
            return json.dumps(event)
        return json.dumps({
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "request_id": getattr(record, "request_id", "-"),
            "logger": record.name,
            "message": message,
        })


# Configure logging with request_id filter
log_filter = RequestIdFilter()
logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
)
for handler in logging.root.handlers:
    handler.addFilter(log_filter)
    handler.setFormatter(JsonLogFormatter())

logger = logging.getLogger("backend.main")
logger.addFilter(log_filter)
rate_limit_buckets: dict[tuple, deque] = defaultdict(deque)


def get_route_template(request: Request) -> str:
    route = request.scope.get("route")
    route_path = getattr(route, "path", None)
    if route_path:
        return route_path
    path = request.url.path
    if path in {BATCH_PATH, CSV_UPLOAD_PATH, CSV_TEMPLATE_PATH, f"{settings.api_prefix}/predictions/export"}:
        return path
    if path.startswith(f"{settings.api_prefix}/predictions/"):
        return f"{settings.api_prefix}/predictions/{{prediction_id}}"
    if path in {"/", "/health", "/ready"}:
        return path
    return "unmatched"


def make_error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    request_id: str | None = None,
) -> JSONResponse:
    """Generate a consistent JSON error response conforming strictly to Step 3 specification."""
    if details is None:
        details = []
    content = {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        },
        "request_id": request_id,
    }
    response = JSONResponse(status_code=status_code, content=content)
    if request_id:
        response.headers["X-Request-ID"] = request_id
    return response


class RequestBodySizeLimitMiddleware:
    """Buffer request bodies only up to the configured cap before routing."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        messages = []
        size = 0
        too_large = False
        while True:
            message = await receive()
            if message["type"] == "http.request":
                size += len(message.get("body", b""))
                if size > settings.max_request_body_bytes:
                    too_large = True
                    messages.clear()
                elif not too_large:
                    messages.append(message)
                if not message.get("more_body", False):
                    break
            elif message["type"] == "http.disconnect":
                if not too_large:
                    messages.append(message)
                break

        if too_large:
            req_id = str(uuid.uuid4())
            response = make_error_response(
                status_code=413,
                code="REQUEST_TOO_LARGE",
                message="Request body exceeds the configured size limit.",
                request_id=req_id,
            )
            await response(scope, receive, send)
            return

        replay = iter(messages)

        async def replay_receive():
            try:
                return next(replay)
            except StopIteration:
                return await receive()

        await self.app(scope, replay_receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("Initializing Battery Recovery Lab API (%s)...", settings.app_version)
    if settings.auto_migrate:
        try:
            import alembic.command
            import alembic.config

            alembic_ini_path = Path(__file__).resolve().parent.parent / "alembic.ini"
            if not alembic_ini_path.is_file():
                raise RuntimeError("Alembic configuration is missing.")
            cfg = alembic.config.Config(str(alembic_ini_path))
            cfg.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
            cfg.attributes["configure_logger"] = False
            alembic.command.upgrade(cfg, "head")
            logger.info("Alembic auto-migration executed: upgrade head.")
        except Exception as e:  # noqa: BLE001 - migrations must fail closed
            logger.critical("Alembic auto-migration failed (%s); startup aborted.", type(e).__name__)
            raise RuntimeError("Database migrations failed; application startup aborted.") from None

    # Load model registry & verified artifacts
    try:
        model_registry.load_registry()
        active = list(model_registry.pipelines.keys())
        logger.info("Loaded %d model pipelines: %s", len(active), active)

        # Idempotently sync model versions to database
        with SessionLocal() as db:
            sync_model_versions(
                db=db,
                manifests=model_registry.manifests,
                verified_active_versions=set(model_registry.pipelines.keys()),
            )
            logger.info("Synchronized model versions into database.")
    except Exception as e:  # noqa: BLE001 - isolate model registry startup failures
        logger.error("Model registry initialization failed (%s).", type(e).__name__)

    yield

    logger.info("Battery Recovery Lab API shutting down.")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Production-ready backend API for estimating battery metal recovery percentages "
        "(Li, Co, Ni, Mn) from hydrometallurgical leaching operating parameters."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)
app.add_middleware(RequestBodySizeLimitMiddleware)

# Request ID middleware
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Attach a generated request_id to context, logs, and response headers."""
    req_id = str(uuid.uuid4())
    request.state.request_id = req_id
    token = request_id_ctx.set(req_id)
    started_at = time.perf_counter()
    try:
        guarded_route = request.url.path.startswith(f"{settings.api_prefix}/predictions")
        if settings.api_key and guarded_route:
            supplied_key = request.headers.get("X-API-Key", "")
            if not secrets.compare_digest(supplied_key, settings.api_key):
                response = make_error_response(
                    status_code=401,
                    code="UNAUTHORIZED",
                    message="A valid API key is required.",
                    request_id=req_id,
                )
            else:
                response = None
        else:
            response = None

        if response is None:
            limit_kind = None
            limit = settings.rate_limit_requests
            path = request.url.path
            if path in {BATCH_PATH, CSV_UPLOAD_PATH}:
                limit_kind = "batch"
                limit = settings.batch_rate_limit_requests
            elif path == f"{settings.api_prefix}/predictions/export":
                limit_kind = "export"
                limit = settings.export_rate_limit_requests
            elif path.startswith(f"{settings.api_prefix}/predictions"):
                limit_kind = "normal"

            if limit_kind:
                now = time.monotonic()
                bucket_key = (request.client.host if request.client else "unknown", limit_kind)
                bucket = rate_limit_buckets[bucket_key]
                window = settings.rate_limit_window_seconds
                while bucket and now - bucket[0] >= window:
                    bucket.popleft()
                if len(bucket) >= limit:
                    response = make_error_response(
                        status_code=429,
                        code="RATE_LIMITED",
                        message="Too many requests. Please retry later.",
                        request_id=req_id,
                    )
                    response.headers["Retry-After"] = str(window)
                else:
                    bucket.append(now)

        if response is None:
            response = await call_next(request)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        route_template = get_route_template(request)
        logger.info(json.dumps({
            "event": "request_completed",
            "request_id": req_id,
            "route": route_template,
            "status": response.status_code,
            "latency_ms": round((time.perf_counter() - started_at) * 1000, 3),
            "model_version": getattr(request.state, "model_version", None),
        }))
        return response
    finally:
        request_id_ctx.reset(token)


# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle FastAPI and Pydantic validation errors."""
    req_id = getattr(request.state, "request_id", None) or request_id_ctx.get("-")
    details = []
    for err in exc.errors():
        loc = err.get("loc", [])
        field = ".".join(str(x) for x in loc[1:]) if len(loc) > 1 else str(loc[-1]) if loc else "body"
        error_type = err.get("type", "")
        if error_type == "missing":
            issue = "Field is required."
        elif error_type == "json_invalid":
            issue = "Request body must be valid JSON."
        else:
            issue = "Invalid value for this field."
        details.append({"field": field, "issue": issue})

    first_msg = details[0]["issue"] if details else "Request validation failed."
    HTTP_422 = getattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", 422)
    return make_error_response(
        status_code=HTTP_422,
        code="VALIDATION_ERROR",
        message=f"Validation failed: {first_msg}",
        details=details,
        request_id=req_id,
    )


@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    """Format HTTPException into the single consistent error structure."""
    req_id = getattr(request.state, "request_id", None) or request_id_ctx.get("-")
    code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        404: "NOT_FOUND",
        422: "VALIDATION_ERROR",
        429: "RATE_LIMITED",
        413: "REQUEST_TOO_LARGE",
        500: "INTERNAL_SERVER_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }
    err_code = code_map.get(exc.status_code, "HTTP_ERROR")
    details = []
    message = ""

    if isinstance(exc.detail, dict):
        err_code = exc.detail.get("code", err_code)
        message = exc.detail.get("message", "Request could not be completed.")
        details = exc.detail.get("details", [])
    else:
        safe_messages = {
            404: "Requested resource was not found.",
            422: "Request validation failed.",
            503: "The requested service is unavailable.",
        }
        message = safe_messages.get(
            exc.status_code,
            "An unexpected error occurred while processing the request."
            if exc.status_code >= 500
            else "Request could not be completed.",
        )

    return make_error_response(
        status_code=exc.status_code,
        code=err_code,
        message=message,
        details=details,
        request_id=req_id,
    )


@app.exception_handler(Exception)
async def global_unhandled_exception_handler(request: Request, exc: Exception):
    """Global catch-all exception handler returning generic 500 error only."""
    req_id = getattr(request.state, "request_id", None) or request_id_ctx.get("-")
    # Log securely without exposing inputs, secrets, or file paths
    route_template = get_route_template(request)
    logger.error(
        "Unhandled internal server error on route=%s (%s).",
        route_template,
        type(exc).__name__,
    )
    return make_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred while processing your request.",
        details=[],
        request_id=req_id,
    )


# -----------------------------------------------------------------------------
# Base & Health Routes
# -----------------------------------------------------------------------------


@app.get("/", tags=["System"])
async def root_index() -> dict[str, Any]:
    """Root endpoint welcoming clients and referencing documentation."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs_url": "/docs",
        "health_check": f"{settings.api_prefix}/health",
        "models_url": f"{settings.api_prefix}/models",
        "predictions_url": f"{settings.api_prefix}/predictions",
    }


@app.get(
    "/health",
    response_model=LivenessResponse,
    tags=["System"],
    summary="Liveness check",
)
@app.get(
    f"{settings.api_prefix}/health",
    response_model=LivenessResponse,
    tags=["System"],
    summary="Liveness check under API prefix",
)
async def health_check() -> LivenessResponse:
    """Report process liveness without probing database or model dependencies."""
    return LivenessResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@app.get("/ready", response_model=ReadinessResponse, tags=["System"], summary="Readiness check")
@app.get(
    f"{settings.api_prefix}/ready",
    response_model=ReadinessResponse,
    tags=["System"],
    summary="Readiness check under API prefix",
)
async def readiness_check(db: Annotated[Session, Depends(get_db)]) -> ReadinessResponse:
    """Report whether required database and model dependencies are available."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - readiness must fail closed on probe errors
        logger.error("Readiness database probe failed (%s).", type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "The service is not ready.",
                "details": [],
            },
        ) from None

    models_loaded = bool(model_registry.pipelines)
    if not models_loaded:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "The service is not ready.",
                "details": [],
            },
        )
    return ReadinessResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        database_connected=True,
        models_loaded=True,
    )


# -----------------------------------------------------------------------------
# Model Registry Routes
# -----------------------------------------------------------------------------


@app.get(
    f"{settings.api_prefix}/models",
    response_model=list[ModelPublicSchema],
    tags=["Models"],
    summary="List registered prediction models",
)
async def get_models() -> list[ModelPublicSchema]:
    """Return manifests for all registered model versions."""
    return model_registry.get_public_models()


@app.get(
    f"{settings.api_prefix}/models/{{model_version}}",
    response_model=ModelPublicSchema,
    tags=["Models"],
    summary="Get model manifest by version identifier",
    responses={404: {"model": ErrorResponse, "description": "Model version not found"}},
)
async def get_model_by_version(model_version: str) -> ModelPublicSchema:
    """Return detailed manifest for a specific model version."""
    model = model_registry.get_public_model(model_version)
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Model version '{model_version}' not found in registry.",
        )
    return model


# -----------------------------------------------------------------------------
# Prediction Routes
# -----------------------------------------------------------------------------


@app.post(
    f"{settings.api_prefix}/predictions",
    response_model=PredictionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Predictions"],
    summary="Generate metal recovery prediction",
    responses={
        404: {"model": ErrorResponse, "description": "Model version not found"},
        422: {"model": ErrorResponse, "description": "Invalid input features or parameter values"},
        503: {"model": ErrorResponse, "description": "Model pipeline unavailable"},
    },
)
async def create_metal_prediction(
    request: PredictionRequest,
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> PredictionResponse:
    """Run model inference to predict battery metal recovery percentage.

    Validates parameters, invokes fitted scikit-learn pipeline, clips prediction
    to 0-100%, and records the request/result in the database.
    """
    if not model_registry.pipelines:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "No prediction model is currently available.",
                "details": [],
            },
        )

    prediction_id = str(uuid.uuid4())

    # Execute prediction with safety checks and warnings
    predicted_val, resolved_version, warnings = model_registry.predict(
        metal=request.metal,
        requested_version=request.model_version,
        inputs=request.inputs,
    )
    http_request.state.model_version = resolved_version

    # Persist record in database
    try:
        save_prediction(
            db=db,
            prediction_id=prediction_id,
            metal=request.metal,
            model_version=resolved_version,
            inputs=request.inputs,
            predicted_recovery_pct=predicted_val,
            warnings=warnings,
            status="SUCCESS",
        )
    except Exception as e:
        db.rollback()
        logger.error("Prediction persistence failed (%s).", type(e).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_SERVER_ERROR",
                "message": "The prediction could not be saved.",
                "details": [],
            },
        ) from e

    return PredictionResponse(
        prediction_id=prediction_id,
        metal=request.metal,
        predicted_recovery_pct=predicted_val,
        model_version=resolved_version,
        warnings=warnings,
    )


def build_batch_predictions(
    metal: TargetMetal,
    model_version: str | None,
    inputs: list[dict[str, Any]],
    *,
    row_numbers: list[int] | None = None,
) -> tuple[BatchPredictionResponse, list[dict[str, Any]]]:
    """Run batch inference and prepare the results and their database records."""
    if not model_registry.pipelines:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "SERVICE_UNAVAILABLE",
                "message": "No prediction model is currently available.",
                "details": [],
            },
        )

    predicted_values, resolved_version, warnings = model_registry.predict_batch(
        metal=metal,
        requested_version=model_version,
        items_inputs=inputs,
        row_numbers=row_numbers,
    )
    predictions = [
        BatchItemResult(
            prediction_id=str(uuid.uuid4()),
            predicted_recovery_pct=value,
            warnings=item_warnings,
        )
        for value, item_warnings in zip(predicted_values, warnings)
    ]
    records = [
        {
            **prediction.model_dump(),
            "metal": metal,
            "model_version": resolved_version,
            "inputs": row,
        }
        for prediction, row in zip(predictions, inputs)
    ]
    return BatchPredictionResponse(
        metal=metal, model_version=resolved_version, predictions=predictions,
    ), records


def persist_prediction_batch(db: Session, records: list[dict[str, Any]]) -> None:
    try:
        save_predictions_batch(db=db, records_data=records)
    except Exception as e:
        db.rollback()
        logger.error("Batch prediction persistence failed (%s).", type(e).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_SERVER_ERROR",
                "message": "The batch predictions could not be saved.",
                "details": [],
            },
        ) from e


@app.post(
    BATCH_PATH,
    response_model=BatchPredictionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Predictions"],
    summary="Generate and persist a batch of metal recovery predictions",
    responses={
        404: {"model": ErrorResponse, "description": "Model version not found"},
        422: {"model": ErrorResponse, "description": "Invalid batch or input features"},
        503: {"model": ErrorResponse, "description": "Model pipeline unavailable"},
    },
)
async def create_batch_metal_predictions(
    request: BatchPredictionRequest,
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> BatchPredictionResponse:
    """Validate all batch inputs, predict them, then save them atomically."""
    result, records = build_batch_predictions(
        request.metal, request.model_version, [item.inputs for item in request.items],
    )
    http_request.state.model_version = result.model_version
    persist_prediction_batch(db, records)
    return result


def csv_model_manifests() -> list[ModelManifestSchema]:
    return [
        model_registry.manifests[model_registry.get_model_version_id(metal)]
        for metal in get_args(TargetMetal)
    ]


@app.get(
    CSV_TEMPLATE_PATH,
    response_class=Response,
    tags=["Predictions"],
    summary="Download the leaching conditions CSV template",
    responses={
        200: {
            "content": {"text/csv": {"schema": {"type": "string"}}},
            "description": "CSV header with the feature columns for the default metal models",
        },
        503: {"model": ErrorResponse, "description": "Default models unavailable or incompatible"},
    },
)
def download_csv_template() -> Response:
    columns = csv_features(csv_model_manifests())
    buffer = io.StringIO()
    csv.writer(buffer).writerow(columns)
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="leaching-conditions-template.csv"'},
    )


@app.post(
    CSV_UPLOAD_PATH,
    response_model=CsvBatchPredictionResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Predictions"],
    summary="Upload leaching conditions and predict recovery for Li, Co, Ni, and Mn",
    responses={
        413: {"model": ErrorResponse, "description": "Upload exceeds the request size limit"},
        422: {"model": ErrorResponse, "description": "Invalid CSV format or feature values"},
        503: {"model": ErrorResponse, "description": "Default models unavailable or incompatible"},
    },
)
def create_csv_predictions(
    file: Annotated[UploadFile, File(description="UTF-8 leaching conditions CSV with 1–100 data rows")],
    db: Annotated[Session, Depends(get_db)],
) -> CsvBatchPredictionResponse:
    """Predict all four metals for each input row and save them in one transaction."""
    manifests = csv_model_manifests()
    csv_rows = read_leaching_csv(file.file.read(), csv_features(manifests))
    row_numbers = [number for number, _ in csv_rows]
    rows = [CsvPredictionRow(row_number=number, predictions={}) for number in row_numbers]
    model_versions = {}
    records = []
    for manifest in manifests:
        names = {feature.name for feature in manifest.features}
        inputs = [{name: value for name, value in row.items() if name in names} for _, row in csv_rows]
        batch, batch_records = build_batch_predictions(
            manifest.metal, manifest.model_version, inputs, row_numbers=row_numbers,
        )
        records.extend(batch_records)
        model_versions[batch.metal] = batch.model_version
        for row, prediction in zip(rows, batch.predictions):
            row.predictions[batch.metal] = prediction

    persist_prediction_batch(db, records)
    return CsvBatchPredictionResponse(model_versions=model_versions, rows=rows)


@app.get(
    f"{settings.api_prefix}/predictions",
    response_model=list[PredictionRecordSchema],
    tags=["Predictions"],
    summary="List past prediction records",
)
async def get_prediction_history(
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
    metal: Annotated[TargetMetal | None, Query(description="Filter history by target metal")] = None,
    model_version: Annotated[str | None, Query(min_length=1, description="Filter by model version")] = None,
    date_from: Annotated[datetime | None, Query(description="Inclusive ISO-8601 lower timestamp")] = None,
    date_to: Annotated[datetime | None, Query(description="Inclusive ISO-8601 upper timestamp")] = None,
    limit: Annotated[int, Query(ge=1, le=500, description="Maximum records to return")] = 50,
    offset: Annotated[int, Query(ge=0, description="Offset for pagination")] = 0,
) -> list[PredictionRecordSchema]:
    """Retrieve historical prediction inquiries from database."""
    http_request.state.model_version = model_version
    normalized_from, normalized_to = normalize_date_filters(date_from, date_to)
    records = list_predictions(
        db=db,
        metal=metal,
        model_version=model_version,
        date_from=normalized_from,
        date_to=normalized_to,
        limit=limit,
        offset=offset,
    )
    return [
        PredictionRecordSchema(
            prediction_id=r.id,
            metal=r.metal,
            model_version=r.model_version,
            inputs=r.inputs,
            predicted_recovery_pct=r.predicted_recovery_pct,
            status=r.status,
            warnings=r.warnings,
            created_at=r.created_at,
        )
        for r in records
    ]


def normalize_date_filters(
    date_from: datetime | None,
    date_to: datetime | None,
) -> tuple[datetime | None, datetime | None]:
    def as_utc(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)
        value = value.astimezone(UTC)
        if settings.database_url.startswith("sqlite"):
            return value.replace(tzinfo=None)
        return value

    normalized_from = as_utc(date_from)
    normalized_to = as_utc(date_to)
    if normalized_from is not None and normalized_to is not None and normalized_from > normalized_to:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "INVALID_DATE_RANGE",
                "message": "date_from must not be later than date_to.",
                "details": [],
            },
        )
    return normalized_from, normalized_to


def csv_safe_cell(value: Any) -> str:
    cell = "" if value is None else str(value)
    return f"'{cell}" if cell.startswith(("=", "+", "-", "@")) else cell


@app.get(
    f"{settings.api_prefix}/predictions/export",
    tags=["Predictions"],
    summary="Export prediction history as JSON or CSV",
)
async def export_prediction_history(
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
    metal: Annotated[TargetMetal | None, Query(description="Filter history by target metal")] = None,
    model_version: Annotated[str | None, Query(min_length=1, description="Filter by model version")] = None,
    date_from: Annotated[datetime | None, Query(description="Inclusive ISO-8601 lower timestamp")] = None,
    date_to: Annotated[datetime | None, Query(description="Inclusive ISO-8601 upper timestamp")] = None,
    format: Annotated[Literal["csv", "json"], Query(description="Export format")] = "csv",
    limit: Annotated[int, Query(ge=1, le=10000, description="Maximum records to export")] = 1000,
) -> Response:
    """Export a bounded, filtered set of prediction records."""
    http_request.state.model_version = model_version
    normalized_from, normalized_to = normalize_date_filters(date_from, date_to)
    records = list_predictions(
        db=db,
        metal=metal,
        model_version=model_version,
        date_from=normalized_from,
        date_to=normalized_to,
        limit=limit,
        offset=0,
    )
    filename_date = datetime.now(UTC).date().isoformat()
    headers = {"Content-Disposition": f'attachment; filename="predictions-{filename_date}.{format}"'}

    if format == "json":
        payload = [
            PredictionRecordSchema(
                prediction_id=record.id,
                metal=record.metal,
                model_version=record.model_version,
                inputs=record.inputs,
                predicted_recovery_pct=record.predicted_recovery_pct,
                status=record.status,
                warnings=record.warnings,
                created_at=record.created_at,
            )
            for record in records
        ]
        return JSONResponse(content=jsonable_encoder(payload), headers=headers)

    base_columns = [
        "prediction_id",
        "timestamp",
        "metal",
        "model_version",
        "predicted_recovery_pct",
    ]
    input_columns = sorted({key for record in records for key in record.inputs})
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    columns = base_columns + input_columns
    writer.writerow([csv_safe_cell(column) for column in columns])
    for record in records:
        values = {
            "prediction_id": record.id,
            "timestamp": record.created_at.isoformat(),
            "metal": record.metal,
            "model_version": record.model_version,
            "predicted_recovery_pct": record.predicted_recovery_pct,
            **record.inputs,
        }
        writer.writerow([csv_safe_cell(values.get(column)) for column in columns])
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )


@app.get(
    f"{settings.api_prefix}/predictions/{{prediction_id}}",
    response_model=PredictionRecordSchema,
    tags=["Predictions"],
    summary="Get single prediction by ID",
    responses={404: {"model": ErrorResponse, "description": "Prediction record not found"}},
)
async def get_single_prediction(
    prediction_id: str,
    http_request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> PredictionRecordSchema:
    """Retrieve details for a specific past prediction."""
    record = get_prediction_by_id(db=db, prediction_id=prediction_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Prediction record '{prediction_id}' not found.",
        )
    http_request.state.model_version = record.model_version
    return PredictionRecordSchema(
        prediction_id=record.id,
        metal=record.metal,
        model_version=record.model_version,
        inputs=record.inputs,
        predicted_recovery_pct=record.predicted_recovery_pct,
        status=record.status,
        warnings=record.warnings,
        created_at=record.created_at,
    )


# -----------------------------------------------------------------------------
# Optional: Mount Static Frontend if available
# -----------------------------------------------------------------------------

site_path = Path(settings.static_site_dir)
if site_path.exists() and (site_path / "index.html").exists():
    app.mount("/site", StaticFiles(directory=str(site_path), html=True), name="site")
    logger.info("Mounted static frontend prototype at /site")
