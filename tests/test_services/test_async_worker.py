import asyncio
import threading

import pytest

from src.services.async_worker import run_async_workflow, run_sync_workflow


@pytest.mark.asyncio
async def test_blocking_workflow_does_not_block_http_event_loop():
    entered = threading.Event()
    release = threading.Event()
    main_thread = threading.get_ident()

    async def workflow(value):
        entered.set()
        assert release.wait(2), "HTTP event loop was blocked"
        assert threading.get_ident() != main_thread
        return value

    task = asyncio.create_task(run_async_workflow(workflow, 42))
    try:
        async with asyncio.timeout(1):
            while not entered.is_set():
                await asyncio.sleep(0.001)
        release.set()
        assert await task == 42
    finally:
        release.set()
        await task


@pytest.mark.asyncio
async def test_workflow_error_reaches_handler():
    async def workflow():
        raise ValueError("failed")

    with pytest.raises(ValueError, match="failed"):
        await run_async_workflow(workflow)


@pytest.mark.asyncio
async def test_cancellation_does_not_release_connection_while_worker_uses_it():
    entered = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    async def workflow():
        entered.set()
        release.wait(2)
        finished.set()

    task = asyncio.create_task(run_async_workflow(workflow))
    try:
        async with asyncio.timeout(1):
            while not entered.is_set():
                await asyncio.sleep(0.001)
        task.cancel()
        await asyncio.sleep(0.01)
        assert not task.done()
        assert not finished.is_set()
    finally:
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert finished.is_set()


@pytest.mark.asyncio
async def test_cancelled_acquisition_releases_resource_returned_by_worker():
    entered, release = threading.Event(), threading.Event()
    cleaned = []

    def acquire():
        entered.set()
        assert release.wait(2)
        return "lease"

    task = asyncio.create_task(run_sync_workflow(acquire, cancellation_cleanup=cleaned.append))
    try:
        async with asyncio.timeout(1):
            while not entered.is_set():
                await asyncio.sleep(0.001)
        task.cancel()
        await asyncio.sleep(0.01)
        assert not task.done()
    finally:
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
    assert cleaned == ["lease"]
