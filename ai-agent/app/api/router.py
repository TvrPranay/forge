from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.core.errors import ServiceError
from app.core.security import require_service
from app.evaluator import jobs
from app.evaluator.http import same_origin
from app.models.evaluation import Accepted, EvaluationRequest
from app.models.common import HealthResponse, ServiceStatus

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    return HealthResponse(status="ok")


v1 = APIRouter(prefix="/api/v1", dependencies=[Depends(require_service)])


@v1.get("/status", response_model=ServiceStatus, tags=["system"])
def status(settings: Settings = Depends(get_settings)) -> ServiceStatus:
    """Authenticated handshake. Reports plainly whether a provider is configured."""
    return ServiceStatus(service="forge-ai-agent", evaluation_available=settings.provider_ready)


@v1.post("/evaluations", response_model=Accepted, status_code=202, tags=["evaluation"])
def create_evaluation(request: EvaluationRequest, settings: Settings = Depends(get_settings)) -> Accepted:
    if not settings.provider_ready:
        raise ServiceError(503, "provider_not_configured",
                           "No AI provider is configured. Set AI_AGENT_API_KEY and AI_AGENT_MODEL.")
    urls = [request.callback_url, *(f.url for f in request.files)]
    if not all(same_origin(url, settings.backend_url) for url in urls):
        raise ServiceError(400, "untrusted_url", "Addresses must point at the configured backend.")
    jobs.submit(request, settings)
    return Accepted(job_id=request.job_id, status="processing")


router.include_router(v1)
