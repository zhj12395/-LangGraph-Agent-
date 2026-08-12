"""长期知识库记忆(Chroma)。

存储历史成功案例的完整推理路径,新任务通过语义检索注入 Planner Prompt。
若 Chroma 或嵌入服务不可用,自动降级为关键词匹配的内存实现。
"""
from __future__ import annotations

import os
from typing import Any


class _FallbackMemory:
    """无 Chroma 时的关键词匹配后备。"""

    def __init__(self) -> None:
        self._docs: list[tuple[str, str, dict[str, Any]]] = []

    async def add(self, text: str, metadata: dict[str, Any] | None = None) -> None:
        self._docs.append((text, text, metadata or {}))

    async def query(self, query: str, k: int = 3) -> list[str]:
        q = query.lower()
        scored: list[tuple[int, str]] = []
        for text, _raw, _meta in self._docs:
            score = sum(1 for tok in q.split() if tok in text.lower())
            if score > 0:
                scored.append((score, text))
        scored.sort(key=lambda x: -x[0])
        return [t for _s, t in scored[:k]]

    async def size(self) -> int:
        return len(self._docs)


class LongTermMemory:
    """长期知识库:优先 Chroma + 智谱嵌入,失败则降级。"""

    def __init__(self) -> None:
        self._impl: Any = None
        self._init_chroma()

    def _init_chroma(self) -> None:
        persist_dir = os.getenv("CHROMA_PERSIST_DIR", ".chroma")
        try:
            import chromadb
            from langchain_community.vectorstores import Chroma

            from .embeddings import ZhipuEmbeddings

            embeddings = ZhipuEmbeddings()
            # 探测嵌入服务是否可用,不可用则降级
            embeddings.embed_query("测试")
            client = chromadb.PersistentClient(path=str(persist_dir))
            self._impl = Chroma(
                collection_name="agent_cases",
                embedding_function=embeddings,
                client=client,
            )
        except Exception as e:  # noqa: BLE001
            print(f"[long_term] Chroma/嵌入不可用,降级为关键词匹配: {e}")
            self._impl = _FallbackMemory()

    async def add(self, text: str, metadata: dict[str, Any] | None = None) -> None:
        if isinstance(self._impl, _FallbackMemory):
            await self._impl.add(text, metadata)
            return
        try:
            await self._impl.aadd_texts([text], metadatas=[metadata or {}])
        except Exception as e:  # noqa: BLE001
            print(f"[long_term] 写入失败: {e}")

    async def query(self, query: str, k: int = 3) -> list[str]:
        if isinstance(self._impl, _FallbackMemory):
            return await self._impl.query(query, k)
        try:
            docs = await self._impl.asimilarity_search(query, k=k)
            return [d.page_content for d in docs]
        except Exception as e:  # noqa: BLE001
            print(f"[long_term] 检索失败: {e}")
            return []

    async def size(self) -> int:
        if isinstance(self._impl, _FallbackMemory):
            return await self._impl.size()
        try:
            return self._impl._collection.count()  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            return 0


_ltm: LongTermMemory | None = None


def get_long_term_memory() -> LongTermMemory:
    global _ltm
    if _ltm is None:
        _ltm = LongTermMemory()
    return _ltm
