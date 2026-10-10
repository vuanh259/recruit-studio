"""Log exception metadata only: never prompts, responses or validation inputs."""
import json
import logging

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
