import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from app.core.config import settings
from app.core.logging import correlation_id_var
from app.db.session import engine

CORRELATION_ID_HEADER = "X-Correlation-Id"

_access_logger = logging.getLogger("sip.access")

REQUEST_COUNTER = Counter(
    "sip_http_requests_total",
    "Total HTTP requests handled by the SIP backend",
    ["method", "path", "status_code"],
)
REQUEST_LATENCY = Histogram(
    "sip_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "path", "status_code"],
)


def configure_observability(app: FastAPI) -> None:
    provider = TracerProvider(
        resource=Resource.create({"service.name": settings.app_name})
    )
    provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint, insecure=True)
        )
    )
    trace.set_tracer_provider(provider)

    FastAPIInstrumentor.instrument_app(app)
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
    HTTPXClientInstrumentor().instrument()

    @app.middleware("http")
    async def observability_middleware(request: Request, call_next):
        # One middleware, not two: the access log line below must run while
        # correlation_id_var is still set, and splitting correlation-id setup
        # from logging/metrics across separate middleware would make that
        # depend on Starlette's middleware nesting order.
        correlation_id = request.headers.get(CORRELATION_ID_HEADER, str(uuid.uuid4()))
        request.state.correlation_id = correlation_id
        token = correlation_id_var.set(correlation_id)
        span = trace.get_current_span()
        span.set_attribute("correlation_id", correlation_id)

        start = time.perf_counter()
        try:
            response = await call_next(request)
            duration = time.perf_counter() - start
            labels = {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
            }
            REQUEST_COUNTER.labels(**labels).inc()
            REQUEST_LATENCY.labels(**labels).observe(duration)
            _access_logger.info(
                "%s %s -> %s (%.1fms)",
                request.method,
                request.url.path,
                response.status_code,
                duration * 1000,
            )
        finally:
            correlation_id_var.reset(token)

        response.headers[CORRELATION_ID_HEADER] = correlation_id
        return response

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
