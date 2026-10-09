"""Keep workflows containing synchronous DB calls off the HTTP event loop."""
import asyncio

from starlette.concurrency import run_in_threadpool


async def run_async_workflow(function, *args, **kwargs):
    # The worker owns this invocation until completion, including cancellation
    # cleanup; the caller must not return its DB lease while it is still in use.
    def execute():
        return asyncio.run(function(*args, **kwargs))

    task = asyncio.create_task(run_in_threadpool(execute))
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
            task.exception()
        raise
