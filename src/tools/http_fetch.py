"""HTTP 抓取工具:获取 URL 文本内容。"""
from __future__ import annotations

import re
from typing import Any


async def http_fetch(args: dict[str, Any]) -> str:
    url = args.get("url", "").strip()
    if not url:
        return "[http_fetch] 缺少 url 参数"
    max_chars = int(args.get("max_chars", 4000))

    import httpx

    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            text = resp.text
    except Exception as e:  # noqa: BLE001
        return f"[http_fetch] 抓取失败: {e}"

    # 简易 HTML -> 文本
    text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.S | re.I)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_chars]
