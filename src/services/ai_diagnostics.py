"""Log exception metadata only: never prompts, responses or validation inputs."""
import json
import logging

from fastapi import HTTPException
from pydantic import ValidationError

logger = logging.getLogger(__name__)


def error_metadata(exc):
    chain = []
    seen = set()
    while exc is not None and id(exc) not in seen and len(chain) < 6:
        seen.add(id(exc))
        item = {"type": type(exc).__name__}
        for name in ("status_code", "code"):
            value = getattr(exc, name, None)
            if isinstance(value, int):
                item[name] = value
        if isinstance(exc, ValidationError):
            # Locations may contain arbitrary dictionary keys; omit string keys.
            item["validation"] = [{"type": e["type"],
                                    "depth": len(e["loc"])}
                                   for e in exc.errors(include_input=False, include_context=False)[:20]]
        chain.append(item)
        exc = exc.__cause__ or exc.__context__
    return chain


def log_ai_failure(stage, exc):
    logger.warning("AI_FAILURE stage=%s metadata=%s", stage,
                   json.dumps(error_metadata(exc), separators=(",", ":")))


def raise_provider_limit(exc):
    """Preserve provider quota failures as retryable API errors, not bad CVs."""
    chain = error_metadata(exc)
    if not any(item.get("code") == 429 or item.get("status_code") == 429
               or item["type"] in {"GoogleRateLimitError", "ResourceExhausted"} for item in chain):
        return
    log_ai_failure("provider_quota", exc)
    raise HTTPException(429, detail={
        "code": "AI_PROVIDER_RATE_LIMIT",
        "message": "Dịch vụ AI đã hết hạn mức hoặc đang giới hạn lượt gọi. Hồ sơ đã lưu; vui lòng thử lại sau hoặc kiểm tra quota của model/API key.",
    }, headers={"Retry-After": "60"}) from exc
