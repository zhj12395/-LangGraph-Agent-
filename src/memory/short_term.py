"""短期工作记忆(InMemoryStore,会话级)。

存储中间推理步骤和工具调用结果,会话结束后清空。
"""
from __future__ import annotations

from typing import Any

try:
    from langchain_core.stores import InMemoryStore as _LCInMemoryStore

    _HAS_LC_STORE = True
except Exception:  # noqa: BLE001
    _HAS_LC_STORE = False


class _DictStore:
    """langchain InMemoryStore 不可用时的轻量后备。"""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    def mset(self, pairs: list[tuple[str, Any]]) -> None:
        for k, v in pairs:
            self._data[k] = v

    def mget(self, keys: list[str]) -> list[Any]:
        return [self._data.get(k) for k in keys]

    def delete(self, keys: list[str]) -> None:
        for k in keys:
            self._data.pop(k, None)

    def keys(self) -> list[str]:
        return list(self._data.keys())


class ShortTermMemory:
    """会话级短期记忆封装。"""

    def __init__(self) -> None:
        self._store = _LCInMemoryStore() if _HAS_LC_STORE else _DictStore()
        self._counter = 0

    def _next_key(self, prefix: str = "step") -> str:
        self._counter += 1
        return f"{prefix}_{self._counter:04d}"

    def add(self, value: Any, key: str | None = None, prefix: str = "step") -> str:
        key = key or self._next_key(prefix)
        self._store.mset([(key, value)])
        return key

    def get(self, key: str) -> Any:
        vals = self._store.mget([key])
        return vals[0] if vals else None

    def get_many(self, keys: list[str]) -> list[Any]:
        return self._store.mget(keys)

    def all_items(self) -> dict[str, Any]:
        if isinstance(self._store, _DictStore):
            return dict(self._store._data)
        # langchain InMemoryStore
        try:
            return {k: self._store.mget([k])[0] for k in self._store.keys()}  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            return {}

    def snapshot(self) -> dict[str, Any]:
        """返回全部短期记忆快照,供注入 Prompt。"""
        return self.all_items()

    def clear(self) -> None:
        if isinstance(self._store, _DictStore):
            self._store._data.clear()
        else:
            keys = self._store.keys()  # type: ignore[attr-defined]
            self._store.delete(list(keys))
        self._counter = 0


_stm: ShortTermMemory | None = None


def get_short_term_memory() -> ShortTermMemory:
    global _stm
    if _stm is None:
        _stm = ShortTermMemory()
    return _stm
