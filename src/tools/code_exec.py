"""代码执行工具:在受限命名空间中执行 Python 代码。

注意:仅用于受信任的 Agent 内部流程,非安全沙箱。"""
from __future__ import annotations

import io
import contextlib
from typing import Any


async def code_exec(args: dict[str, Any]) -> str:
    code = args.get("code", "")
    if not code.strip():
        return "[code_exec] 缺少 code 参数"

    buf = io.StringIO()
    sandbox_globals: dict[str, Any] = {"__name__": "__sandbox__"}

    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(compile(code, "<agent_code>", "exec"), sandbox_globals)  # noqa: S102
    except Exception as e:  # noqa: BLE001
        return f"[code_exec] 执行出错: {e}\n输出:\n{buf.getvalue()}"

    out = buf.getvalue().strip()
    return out if out else "[code_exec] 执行完成(无输出)"
