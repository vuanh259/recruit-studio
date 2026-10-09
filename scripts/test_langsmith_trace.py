"""Send one privacy-safe diagnostic trace to the configured LangSmith project."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langsmith.run_trees import get_cached_client

from src.core.tracing import trace_backend, tracing_enabled


@trace_backend("diagnostic.trace_smoke_test")
def smoke_test(*, run_key: str, force: bool) -> dict[str, object]:
    return {"status": "ok", "reused": False}


def main() -> int:
    if not tracing_enabled():
        print("ERROR: LangSmith tracing is disabled or its API key is invalid.")
        return 1

    result = smoke_test(run_key="manual-smoke-test", force=True)
    get_cached_client().flush(timeout=15)
    print(f"Trace submitted successfully: {result['status']}")
    print("Trace name: diagnostic.trace_smoke_test")
    return 0


if __name__ == "__main__":
    sys.exit(main())
