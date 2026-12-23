import re
import uuid

from fastapi import FastAPI, Request

from app.api.router import router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging

_SAFE = re.compile(r"^[A-Za-z0-9\-]{8,64}$")


def create_app() -> FastAPI:
    settings = get_settings()  # fails fast if the service token is missing or short
    configure_logging(settings.log_level)
    docs = settings.environment == "development"
    app = FastAPI(title="FORGE AI Agent", version="0.1.0",
                  docs_url="/docs" if docs else None, redoc_url=None,
                  openapi_url="/openapi.json" if docs else None)

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        incoming = request.headers.get("x-request-id", "")
        request.state.request_id = incoming if _SAFE.match(incoming) else uuid.uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    register_error_handlers(app)
    app.include_router(router)
    return app
