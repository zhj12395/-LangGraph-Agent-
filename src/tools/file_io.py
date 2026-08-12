"""本地文件读写工具。"""
from __future__ import annotations

from pathlib import Path
from typing import Any


async def file_read(args: dict[str, Any]) -> str:
    path = args.get("path", "").strip()
    if not path:
        return "[file_read] 缺少 path 参数"
    p = Path(path)
    if not p.exists():
        return f"[file_read] 文件不存在: {path}"
    try:
        return p.read_text(encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        return f"[file_read] 读取失败: {e}"


async def file_write(args: dict[str, Any]) -> str:
    path = args.get("path", "").strip()
    content = args.get("content", "")
    if not path:
        return "[file_write] 缺少 path 参数"
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"[file_write] 已写入 {len(content)} 字符到 {path}"
    except Exception as e:  # noqa: BLE001
        return f"[file_write] 写入失败: {e}"
