"""知识库查询工具:查询长期记忆(Chroma)。"""
from __future__ import annotations

from typing import Any


async def knowledge_query(args: dict[str, Any]) -> str:
    query = args.get("query", "").strip()
    top_k = int(args.get("top_k", 3))
    if not query:
        return "[knowledge_query] 缺少 query 参数"

    try:
        from ..memory.long_term import get_long_term_memory

        mem = get_long_term_memory()
        docs = await mem.query(query, k=top_k)
    except Exception as e:  # noqa: BLE001
        return f"[knowledge_query] 查询失败: {e}"

    if not docs:
        return f"[knowledge_query] 知识库中未找到与 '{query}' 相关的内容"

    lines = [f"{i}. {d}" for i, d in enumerate(docs, 1)]
    return "\n\n".join(lines)
