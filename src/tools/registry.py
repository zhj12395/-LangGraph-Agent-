"""工具注册中心。

根据 YAML(tools.yaml)声明加载具体工具实现,统一以 async (args: dict) -> str 接口暴露。
"""
from __future__ import annotations

from typing import Any, Callable, Awaitable

ToolFunc = Callable[[dict[str, Any]], Awaitable[str]]


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolFunc] = {}
        self._descriptions: dict[str, dict[str, Any]] = {}

    def register(self, name: str, func: ToolFunc, meta: dict[str, Any] | None = None) -> None:
        self._tools[name] = func
        self._descriptions[name] = meta or {}

    def get(self, name: str) -> ToolFunc | None:
        return self._tools.get(name)

    def describe(self, name: str) -> dict[str, Any]:
        return self._descriptions.get(name, {})

    def available(self) -> list[str]:
        return list(self._tools.keys())

    async def call(self, name: str, args: dict[str, Any]) -> str:
        func = self.get(name)
        if func is None:
            return f"[工具未注册] {name}"
        try:
            return await func(args)
        except Exception as e:  # noqa: BLE001
            return f"[工具执行失败] {name}: {e}"


_registry: ToolRegistry | None = None


def get_registry() -> ToolRegistry:
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
        _register_defaults(_registry)
    return _registry


def _register_defaults(reg: ToolRegistry) -> None:
    """注册 6 类默认工具。"""
    from . import web_search, http_fetch, file_io, code_exec, calculator, knowledge_query

    reg.register(
        "web_search",
        web_search.web_search,
        {"name": "web_search", "description": "通过 DuckDuckGo 进行网络搜索"},
    )
    reg.register(
        "http_fetch",
        http_fetch.http_fetch,
        {"name": "http_fetch", "description": "抓取指定 URL 的网页文本内容"},
    )
    reg.register(
        "file_read",
        file_io.file_read,
        {"name": "file_read", "description": "读取本地文件内容"},
    )
    reg.register(
        "file_write",
        file_io.file_write,
        {"name": "file_write", "description": "将内容写入本地文件"},
    )
    reg.register(
        "code_exec",
        code_exec.code_exec,
        {"name": "code_exec", "description": "执行 Python 代码片段并返回输出"},
    )
    reg.register(
        "calculator",
        calculator.calculator,
        {"name": "calculator", "description": "安全数学表达式求值"},
    )
    reg.register(
        "knowledge_query",
        knowledge_query.knowledge_query,
        {"name": "knowledge_query", "description": "查询长期知识库(Chroma)相关案例"},
    )
