"""智谱 GLM 嵌入(直接调用 /v4/embeddings,避免 langchain-openai 兼容性问题)。"""
from __future__ import annotations

import asyncio
from typing import Any

import httpx
from langchain_core.embeddings import Embeddings

from ..llm import ZHIPU_API_KEY, ZHIPU_BASE_URL


class ZhipuEmbeddings(Embeddings):
    """实现 langchain Embeddings 接口,直连智谱 embedding-3。"""

    model: str = "embedding-3"

    def _post(self, inputs: list[str]) -> list[list[float]]:
        with httpx.Client(timeout=30) as client:
            resp = client.post(
                f"{ZHIPU_BASE_URL}/embeddings",
                headers={"Authorization": f"Bearer {ZHIPU_API_KEY}"},
                json={"model": self.model, "input": inputs},
            )
            resp.raise_for_status()
            data = resp.json()
        return [item["embedding"] for item in data["data"]]

    async def _apost(self, inputs: list[str]) -> list[list[float]]:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{ZHIPU_BASE_URL}/embeddings",
                headers={"Authorization": f"Bearer {ZHIPU_API_KEY}"},
                json={"model": self.model, "input": inputs},
            )
            resp.raise_for_status()
            data = resp.json()
        return [item["embedding"] for item in data["data"]]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._post(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._post([text])[0]

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return await self._apost(texts)

    async def aembed_query(self, text: str) -> list[float]:
        return (await self._apost([text]))[0]
