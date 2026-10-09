import asyncio
import threading
from unittest.mock import AsyncMock

import pytest

from src.services import security_controls as security


@pytest.mark.asyncio
@pytest.mark.parametrize("operation", ["middleware", "provider"])
async def test_security_state_wait_does_not_block_event_loop(monkeypatch, operation):
    entered, unblock = threading.Event(), threading.Event()
    main_thread = threading.get_ident()
    released = []

    def admission(*args):
        assert threading.get_ident() != main_thread
        entered.set()
        assert unblock.wait(2), "Security state blocked the event loop"
        return "lease" if operation == "middleware" else (args[0], "lease")

    def cleanup(lease):
        assert threading.get_ident() != main_thread
        released.append(lease)

    monkeypatch.setattr(security, "release_lease", cleanup)
    if operation == "middleware":
        monkeypatch.setattr(security, "_admit_api", admission)
        handler = AsyncMock()
        middleware = security.SecurityLimitsMiddleware(handler)
        task = asyncio.create_task(middleware(
            {"type": "http", "path": "/api/v1/jobs", "headers": [], "client": ("local", 1)},
            AsyncMock(return_value={"type": "http.request", "body": b""}), AsyncMock(),
        ))
    else:
        handler = AsyncMock(return_value="done")
        provider = security.GuardedProvider(type("Provider", (), {"ainvoke": handler})())
        monkeypatch.setattr(provider, "_begin", admission)
        task = asyncio.create_task(provider.ainvoke("input"))
    try:
        async with asyncio.timeout(1):
            while not entered.is_set():
                await asyncio.sleep(0.001)
        assert not task.done()
    finally:
        unblock.set()
        await task
    handler.assert_awaited_once()
    assert released == ["lease"]
