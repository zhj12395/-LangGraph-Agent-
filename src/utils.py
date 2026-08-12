"""通用工具函数。"""
from __future__ import annotations

import json
import re
from typing import Any


def extract_json(text: str) -> Any:
    """从 LLM 输出中提取 JSON(支持 ```json 代码块、裸 JSON)。"""
    if not text:
        return None
    # 1. 代码块
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    candidate = m.group(1).strip() if m else text.strip()
    # 2. 直接解析
    try:
        return json.loads(candidate)
    except Exception:  # noqa: BLE001
        pass
    # 3. 找第一个 { 或 [ 到最后一个 } 或 ]
    start = min(
        [i for i in (candidate.find("{"), candidate.find("[")) if i != -1],
        default=-1,
    )
    if start == -1:
        return None
    last_obj = candidate.rfind("}")
    last_arr = candidate.rfind("]")
    end = max(last_obj, last_arr)
    if end <= start:
        return None
    try:
        return json.loads(candidate[start : end + 1])
    except Exception:  # noqa: BLE001
        return None


def log_step(trace: list[str], msg: str) -> None:
    trace.append(msg)
