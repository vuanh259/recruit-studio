from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.agents.graph import agent
from src.agents.nodes import example_node


@pytest.mark.asyncio
async def test_agent_basic_flow():
    result = await agent.ainvoke({"query": "Hello"})
    assert "response" in result


@pytest.mark.asyncio
async def test_agent_state_structure():
    result = await agent.ainvoke({"query": "Test query"})
    assert isinstance(result, dict)
    assert "query" in result


@pytest.mark.asyncio
async def test_agent_uses_grounded_rag_answer_when_explicitly_enabled(monkeypatch):
    monkeypatch.setattr(
        example_node,
        "get_settings",
        lambda: SimpleNamespace(rag_agent_enabled=True),
    )
    invoke = AsyncMock(return_value=('{"answer":"Grounded answer","sources":[{"chunk_id":"chunk-1"}]}'))
    monkeypatch.setattr(example_node, "search_knowledge", SimpleNamespace(ainvoke=invoke))

    result = await agent.ainvoke({"query": "What evidence is available?"})

    assert result["response"] == "Grounded answer"
    assert "chunk-1" in result["context"]
    invoke.assert_awaited_once()
