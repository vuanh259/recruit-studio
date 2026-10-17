"""Inject a real paced provider into the existing synchronous product question generator."""
from __future__ import annotations

import asyncio
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from benchmark.reliability import PacedLLM, ProviderPacer
from src.services import interview_service
from src.services.llm import get_llm

CURRENT_BRIDGE: ContextVar[Any] = ContextVar("benchmark_interview_bridge", default=None)


@contextmanager
def question_provider_scope() -> Iterator[None]:
    """CLI-only dependency injection; no prompts, product fallback rules or scores are changed."""
    original = interview_service.get_llm
    original_fallback = interview_service._distinct_fallback

    def resolve() -> Any:
        """Each worker/thread gets its own provider through propagated contextvars."""
        return CURRENT_BRIDGE.get() or original()

    def fallback(seed: dict, accepted: list, previous: str | None) -> str:
        """Record the actual product fallback path, not a guess based on similar wording."""
        question = original_fallback(seed, accepted, previous)
        bridge = CURRENT_BRIDGE.get()
        if bridge is not None:
            bridge.fallbacks.append((seed["level"], question))
        return question

    interview_service.get_llm = resolve
    interview_service._distinct_fallback = fallback
    try:
        yield
    finally:
        interview_service.get_llm = original
        interview_service._distinct_fallback = original_fallback


class QuestionBridge:
    """Bridge a product thread to the live async pacing lane without blocking the event loop."""

    def __init__(self, pacer: ProviderPacer) -> None:
        """Use the real configured provider with exactly one owner of transport retries."""
        self.loop = asyncio.get_running_loop()
        self.llm = PacedLLM(get_llm(max_retries=0), pacer)
        self.generated: list[str] = []
        self.fallbacks: list[tuple[int, str]] = []
        self.pending: list[Any] = []
        self.active = True

    def with_structured_output(self, schema: type) -> Any:
        """Bind exactly the schema requested by the product, with quota accounting."""
        if not self.active:
            raise RuntimeError("Benchmark question task cancelled")
        return SyncQuestions(self, self.llm.with_structured_output(schema))

    def cancel(self) -> None:
        """Wake the product thread before restoring process-level provider/settings overrides."""
        self.active = False
        for future in tuple(self.pending):
            future.cancel()


class SyncQuestions:
    """No synthetic provider outputs: return the real model's structured response to the app."""

    def __init__(self, bridge: QuestionBridge, llm: PacedLLM) -> None:
        """Keep per-evaluation generated questions for detecting product fallback use."""
        self.bridge, self.llm = bridge, llm

    def invoke(self, messages: Any) -> Any:
        """Run only from the product worker thread; the shared async lane performs actual I/O."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop is self.bridge.loop:
            raise RuntimeError("Synchronous bridge cannot run on the main event loop")
        future = asyncio.run_coroutine_threadsafe(self.llm.ainvoke(messages), self.bridge.loop)
        self.bridge.pending.append(future)
        if not self.bridge.active:
            future.cancel()
        try:
            result = future.result()
        finally:
            self.bridge.pending.remove(future)
        values = result.get("questions", [result]) if isinstance(result, dict) else result.questions if hasattr(result, "questions") else [result]
        self.bridge.generated.extend((item["question"] if isinstance(item, dict) else item.question).strip() for item in values)
        return result


def question_source(bridge: QuestionBridge, seed: dict, question: str) -> str:
    """A locally substituted answer stays fallback even if a model once wrote identical text."""
    if (seed["level"], question) in bridge.fallbacks:
        return "local_fallback"
    return "llm" if question in bridge.generated else "unverified"


async def generate_questions(seeds: list[dict], pacer: ProviderPacer) -> dict:
    """Measure the actual product generator, disclosing every local fallback question."""
    bridge = QuestionBridge(pacer)
    token = CURRENT_BRIDGE.set(bridge)
    task = asyncio.create_task(asyncio.to_thread(interview_service._draft_questions, seeds))
    try:
        questions = await asyncio.shield(task)
    except asyncio.CancelledError:
        bridge.cancel()
        await asyncio.shield(task)
        raise
    finally:
        CURRENT_BRIDGE.reset(token)
    checks = [interview_service._question_problem(seed, question, questions[:index], None)
              for index, (seed, question) in enumerate(zip(seeds, questions, strict=True))]
    return {"questions": [{"level": seed["level"], "criterion": seed["criterion"], "question": question,
                "cv_excerpt": seed["cv_excerpt"], "jd_excerpt": seed["jd_excerpt"],
                "source": question_source(bridge, seed, question), "rule_problem": problem}
            for seed, question, problem in zip(seeds, questions, checks, strict=True)],
            "question_count": len(questions), "rules_pass": len(questions) == 3 and not any(checks),
            "fallback_count": sum(question_source(bridge, seed, question) != "llm"
                                  for seed, question in zip(seeds, questions, strict=True))}
