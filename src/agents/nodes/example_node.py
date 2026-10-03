import json

from src.agents.state import AgentState
from src.agents.tools.example_tool import search_knowledge
from src.config import get_settings


async def analyze_node(state: AgentState) -> dict:
    """Phân tích query từ user."""
    query = state.get("query", "")

    if not get_settings().rag_agent_enabled:
        return {
            "analysis": f"Phân tích: {query}",
            "metadata": {"rag_enabled": False},
        }

    try:
        raw_result = await search_knowledge.ainvoke({"query": query})
        result = json.loads(raw_result)
        sources = result.get("sources", [])
        return {
            "analysis": f"Đã truy xuất {len(sources)} đoạn ngữ cảnh.",
            "context": json.dumps(sources, ensure_ascii=False),
            "metadata": {
                "rag_enabled": True,
                "rag_answer": result.get("answer", ""),
            },
        }
    except Exception:
        return {
            "analysis": "RAG retrieval không khả dụng.",
            "metadata": {"rag_enabled": True, "rag_error": True},
        }


async def respond_node(state: AgentState) -> dict:
    """Tạo response từ analysis."""
    analysis = state.get("analysis", "")
    error = state.get("error")

    if error:
        return {"response": f"Lỗi: {error}"}

    metadata = state.get("metadata", {})
    if metadata.get("rag_answer"):
        return {"response": metadata["rag_answer"]}
    if metadata.get("rag_error"):
        return {"response": "Không thể truy vấn knowledge base lúc này."}

    response = f"Kết quả dựa trên phân tích: {analysis}"

    return {"response": response}
