"""Keep workflows containing synchronous DB calls off the HTTP event loop."""
import asyncio
import threading

from starlette.concurrency import run_in_threadpool

_loop_lock = threading.Lock()
_workflow_loop: asyncio.AbstractEventLoop | None = None


def _shared_workflow_loop() -> asyncio.AbstractEventLoop:
    """One event loop for the whole process.

    AI SDK HTTP clients bind to the loop that created them. Running each workflow
    with its own asyncio.run() let a client from a finished loop be reused or closed
    in a later one ("Event loop is closed"). A single long-lived loop avoids that.
    """
    global _workflow_loop
    with _loop_lock:
        if _workflow_loop is None or _workflow_loop.is_closed():
            loop = asyncio.new_event_loop()
            threading.Thread(target=loop.run_forever, name="workflow-loop", daemon=True).start()
            _workflow_loop = loop
        return _workflow_loop


def run_workflow_coroutine(coroutine):
    """Run a coroutine on the shared loop from a worker thread and wait for its result."""
    return asyncio.run_coroutine_threadsafe(coroutine, _shared_workflow_loop()).result()


async def run_async_workflow(function, *args, **kwargs):
    # The worker owns this invocation until completion, including cancellation
    # cleanup; the caller must not return its DB lease while it is still in use.
    def execute():
        return run_workflow_coroutine(function(*args, **kwargs))

    return await run_sync_workflow(execute)


async def run_sync_workflow(function, *args, cancellation_cleanup=None, **kwargs):
    """Drain a cancelled worker before returning; clean up acquired resources."""
    task = asyncio.create_task(run_in_threadpool(function, *args, **kwargs))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        # asyncio Task.cancel() can bypass AnyIO's cancellation shield. Drain
        # the worker before allowing dependency cleanup to release its lease.
        while not task.done():
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not task.cancelled():
            error = task.exception()
            if error is None and cancellation_cleanup is not None:
                await run_sync_workflow(cancellation_cleanup, task.result())
        raise
