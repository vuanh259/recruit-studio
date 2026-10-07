import asyncio

import pytest

from benchmark.reliability import ProviderPacer, decode_response, transient_error
from benchmark.run_benchmark import Dataset, run, write_reports
from benchmark.tests.test_runner import case, output


def test_fenced_json_keeps_raw_and_report_works(tmp_path):
    raw = "```json\n" + output().model_dump_json() + "\n```"

    async def invoke(method, item):
        return {"response": raw}

    dataset = Dataset(name="fence", cases=[case()])
    rows = asyncio.run(run(dataset, invoke, repetitions=1))
    assert all(r["schema_valid"] and not r["raw_schema_valid"] for r in rows)
    assert rows[0]["raw"]["response"] == raw
    assert rows[0]["normalization"] == "markdown_fence_removed"
    write_reports(tmp_path / "report", dataset, rows, {})


@pytest.mark.parametrize("text", ["```json\ninvalid\n```", "Explanation\n```json\n{}\n```", '{"fit_score": 200}'])
def test_no_repair_or_json_extraction(text):
    with pytest.raises(ValueError):
        decode_response(text)


def test_wrapped_rate_limit_detected():
    class GoogleRateLimitError(Exception):
        pass
    wrapper = ValueError("Parser failed")
    wrapper.__cause__ = GoogleRateLimitError("quota")
    assert transient_error(wrapper)
    assert not transient_error(ValueError("invalid schema"))


def test_bounded_backoff_retries(monkeypatch):
    class GoogleRateLimitError(Exception):
        pass
    sleeps = []
    calls = []

    async def sleep(seconds):
        sleeps.append(seconds)

    async def request(messages):
        calls.append(messages)
        if len(calls) < 3:
            raise GoogleRateLimitError("quota")
        return "ok"

    monkeypatch.setattr("benchmark.reliability.asyncio.sleep", sleep)
    pacer = ProviderPacer(retries=2, backoff=10, jitter=0)
    assert asyncio.run(pacer.invoke(request, "message")) == "ok"
    assert sleeps == [10, 20]
    assert len(pacer.events) == 3


def test_permanent_error_not_retried_and_rate_limit_exhausts():
    class GoogleRateLimitError(Exception):
        pass

    async def permanent(messages):
        raise ValueError("bad schema")

    async def limited(messages):
        raise GoogleRateLimitError("quota")

    pacer = ProviderPacer(retries=3, backoff=0, jitter=0)
    with pytest.raises(ValueError):
        asyncio.run(pacer.invoke(permanent, []))
    assert len(pacer.events) == 1
    with pytest.raises(GoogleRateLimitError):
        asyncio.run(pacer.invoke(limited, []))
    assert len(pacer.events) == 5


def test_request_pacing(monkeypatch):
    sleeps = []

    async def sleep(seconds):
        sleeps.append(seconds)

    async def request(messages):
        return "ok"

    monkeypatch.setattr("benchmark.reliability.asyncio.sleep", sleep)
    monkeypatch.setattr("benchmark.reliability.monotonic", lambda: 100)
    pacer = ProviderPacer(interval=6)

    async def twice():
        await pacer.invoke(request, [])
        await pacer.invoke(request, [])
    asyncio.run(twice())
    assert sleeps == [6]
