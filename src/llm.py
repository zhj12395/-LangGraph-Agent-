"""LLM 客户端:接入智谱 GLM(OpenAI 兼容接口)。"""
from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
ZHIPU_BASE_URL = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
ZHIPU_MODEL = os.getenv("ZHIPU_MODEL", "glm-4-flash")
ZHIPU_TEMPERATURE = float(os.getenv("ZHIPU_TEMPERATURE", "0.7"))


@lru_cache(maxsize=1)
def get_llm(temperature: float | None = None):
    """返回一个复用的 ChatOpenAI 实例,指向智谱 GLM。"""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=ZHIPU_MODEL,
        api_key=ZHIPU_API_KEY,
        base_url=ZHIPU_BASE_URL,
        temperature=ZHIPU_TEMPERATURE if temperature is None else temperature,
        timeout=60,
        max_retries=2,
    )


async def ainvoke_llm(prompt: str, system: str | None = None, temperature: float | None = None) -> str:
    """便捷调用:同步返回文本结果。"""
    llm = get_llm(temperature)
    messages: list = []
    if system:
        from langchain_core.messages import SystemMessage

        messages.append(SystemMessage(content=system))
    from langchain_core.messages import HumanMessage

    messages.append(HumanMessage(content=prompt))
    resp = await llm.ainvoke(messages)
    return resp.content if isinstance(resp.content, str) else str(resp.content)
