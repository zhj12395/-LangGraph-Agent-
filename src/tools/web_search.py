"""网络搜索工具(DuckDuckGo)。

带超时保护,避免在网络受限环境下长时间挂起。
"""
from __future__ import annotations

import asyncio
from typing import Any


def _sync_search(query: str, max_results: int) -> list[dict[str, Any]]:
    from duckduckgo_search import DDGS

    ddgs = DDGS(timeout=10)
    try:
        return list(ddgs.text(query, max_results=max_results))
    finally:
        try:
            ddgs.close()
        except Exception:  # noqa: BLE001
            pass


async def web_search(args: dict[str, Any]) -> str:
    query = args.get("query", "").strip()
    max_results = int(args.get("max_results", 5))
    if not query:
        return "[web_search] 缺少 query 参数"

    try:
        from duckduckgo_search import DDGS  # noqa: F401
    except Exception:  # noqa: BLE001
        return "[web_search] duckduckgo_search 未安装,无法联网搜索"

    try:
        # 在线程中执行并加超时,避免网络受限时挂起
        results = await asyncio.wait_for(
            asyncio.to_thread(_sync_search, query, max_results),
            timeout=15,
        )
    except asyncio.TimeoutError:
        return f"[web_search] 搜索超时(网络受限?) query='{query}'"
    except Exception as e:  # noqa: BLE001
        return f"[web_search] 搜索失败: {e}"

    if not results:
        return f"[web_search] 未找到与 '{query}' 相关的结果"

    lines = []
    for i, r in enumerate(results, 1):
        title = r.get("title", "")
        body = r.get("body", "")
        href = r.get("href", "")
        lines.append(f"{i}. {title}\n   {body}\n   来源: {href}")
    return "\n\n".join(lines)
