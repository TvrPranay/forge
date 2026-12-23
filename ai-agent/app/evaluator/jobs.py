"""Runs evaluations in the background and reports each result to the backend with a signature."""
import hashlib
import hmac
import json
import logging
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

from app.core.config import Settings, get_settings
from app.core.errors import ServiceError
from app.models.evaluation import EvaluationRequest

from .engine import evaluate
from .http import fetch
from .provider import ProviderError

logger = logging.getLogger("ai_agent")
_running: set[str] = set()
_recent: deque[float] = deque()
_lock = threading.Lock()


@lru_cache
def pool() -> ThreadPoolExecutor:
    return ThreadPoolExecutor(max_workers=get_settings().workers)


def submit(request: EvaluationRequest, settings: Settings) -> None:
    with _lock:
        if request.job_id in _running:
            return
        now = time.time()
        while _recent and now - _recent[0] > 3600:
            _recent.popleft()
        if len(_recent) >= settings.max_jobs_per_hour or len(_running) >= 50:
            raise ServiceError(429, "rate_limited", "Too many evaluations. Try again later.")
        _recent.append(now)
        _running.add(request.job_id)
    pool().submit(run, request, settings)


def report(request: EvaluationRequest, settings: Settings, body: dict) -> None:
    raw = json.dumps({"job_id": request.job_id, **body}).encode()
    for attempt in range(4):
        stamp = str(int(time.time()))
        signature = hmac.new(settings.service_token.get_secret_value().encode(), stamp.encode() + b"." + raw, hashlib.sha256).hexdigest()
        try:
            fetch(request.callback_url, limit=100_000, data=raw, headers={
                "Content-Type": "application/json", "X-Forge-Timestamp": stamp, "X-Forge-Signature": signature})
            return
        except Exception:
            logger.warning("Callback attempt %s failed for job %s", attempt + 1, request.job_id)
            time.sleep(2 ** attempt)


def run(request: EvaluationRequest, settings: Settings) -> None:
    try:
        result, usage = evaluate(request, settings)
        report(request, settings, {"status": "completed", "report": result, "usage": usage})
    except ProviderError as error:
        report(request, settings, {"status": "failed", "error": str(error)})
    except Exception:
        logger.exception("Evaluation %s failed", request.job_id)
        report(request, settings, {"status": "failed", "error": "The evaluation failed inside the AI service."})
    finally:
        with _lock:
            _running.discard(request.job_id)
