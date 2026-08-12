"""Worker:执行单个子任务。

- 若子任务分配了工具,先调用工具获取数据,再用 LLM 综合;
- 否则直接用 LLM 推理产出结果。
- 中间步骤写入短期记忆。

worker_pool 节点用 asyncio.gather 并行执行同一批次的多个 Worker。
"""
from __future__ import annotations

import asyncio
from typing import Any

from ..state import AgentState, SubTask
from ..tools.registry import get_registry
from ..memory.short_term import get_short_term_memory
from ..utils import extract_json, log_step
from .base import BaseRole

# 需要“取数”语义的工具:用子任务描述作为 query 调用
_FETCH_TOOLS = {"web_search", "http_fetch", "knowledge_query"}


class Worker(BaseRole):
    name = "worker"

    async def execute(self, subtask: SubTask, state: AgentState) -> dict[str, Any]:
        task = state["task"]
        scenario = state.get("scenario", "default")
        stm = get_short_term_memory()

        tool_name = subtask.get("assigned_tool", "") or ""
        tool_output = ""

        # 1. 工具调用阶段
        if tool_name:
            registry = get_registry()
            if registry.get(tool_name):
                args = await self._build_tool_args(tool_name, subtask, scenario)
                stm.add({"subtask": subtask["id"], "tool": tool_name, "args": args}, prefix="tool_call")
                tool_output = await registry.call(tool_name, args)
                stm.add({"subtask": subtask["id"], "tool_output": tool_output}, prefix="tool_result")
            else:
                tool_output = f"(工具 {tool_name} 未注册,改为纯推理)"

        # 2. LLM 综合阶段
        memory_snapshot = stm.snapshot()
        prompt = self.render(
            task=task,
            scenario=scenario,
            subtask_id=subtask["id"],
            subtask_name=subtask["name"],
            subtask_description=subtask["description"],
            tool_used=tool_name or "(无)",
            tool_output=tool_output or "(无工具输出)",
            short_term_memory=self._fmt_memory(memory_snapshot),
        )
        result = await self.run_llm(prompt, temperature=0.4)

        stm.add({"subtask": subtask["id"], "result": result}, prefix="result")

        return {
            "subtask_id": subtask["id"],
            "subtask_name": subtask["name"],
            "description": subtask["description"],
            "tool_used": tool_name,
            "result": result,
            "status": "done",
        }

    async def _build_tool_args(self, tool_name: str, subtask: SubTask, scenario: str) -> dict[str, Any]:
        """让 LLM 根据子任务生成工具入参(JSON)。失败则用描述兜底。"""
        desc = subtask["description"]
        if tool_name in _FETCH_TOOLS:
            # 简单兜底:用子任务描述作 query
            return {"query": desc, "max_results": 5}
        if tool_name == "file_read":
            return {"path": desc.strip().split()[0] if desc.strip() else ""}
        if tool_name == "calculator":
            return {"expr": desc.strip()}
        if tool_name == "code_exec":
            # 让 LLM 生成代码
            prompt = (
                "请根据以下子任务生成一段可执行的 Python 代码。要求:\n"
                "1. 只输出代码本身,不要解释,不要 markdown 代码块标记;\n"
                "2. 必须是同步代码,不要使用 async/await;\n"
                "3. 不要定义 main 函数,直接写可执行语句;\n"
                "4. 用 print 输出关键结果。\n"
                f"子任务:\n{desc}"
            )
            code = await self.run_llm(prompt, temperature=0.2)
            # 去除可能的代码块标记
            import re

            m = re.search(r"```(?:python)?\s*(.*?)```", code, re.S)
            return {"code": (m.group(1).strip() if m else code.strip())}
        if tool_name == "file_write":
            return {"path": f"outputs/{subtask['id']}.md", "content": desc}
        return {"query": desc}

    @staticmethod
    def _fmt_memory(snapshot: dict[str, Any]) -> str:
        if not snapshot:
            return "(暂无)"
        lines = []
        for k, v in list(snapshot.items())[-10:]:
            lines.append(f"- {k}: {str(v)[:200]}")
        return "\n".join(lines)


async def worker_pool_node(state: AgentState) -> dict[str, Any]:
    """并行执行 current_batch 中的所有子任务(asyncio.gather)。"""
    batch = list(state.get("current_batch", []))
    plan: list[SubTask] = list(state.get("plan", []))
    trace = list(state.get("trace", []))
    worker_results = list(state.get("worker_results", []))

    if not batch:
        return {}

    targets = [t for t in plan if t["id"] in batch]
    worker = Worker()

    # 无依赖子任务并行派发
    results = await asyncio.gather(
        *(worker.execute(t, state) for t in targets), return_exceptions=True
    )

    for t, r in zip(targets, results):
        if isinstance(r, Exception):
            t["status"] = "failed"
            t["result"] = f"执行异常: {r}"
            worker_results.append(
                {
                    "subtask_id": t["id"],
                    "subtask_name": t["name"],
                    "description": t["description"],
                    "tool_used": t.get("assigned_tool", ""),
                    "result": f"执行异常: {r}",
                    "status": "failed",
                }
            )
        else:
            t["status"] = "done"
            t["result"] = r["result"]
            worker_results.append(r)

    log_step(
        trace,
        f"[WorkerPool] 批次 {batch} 完成: "
        + ", ".join(f"{t['id']}={t['status']}" for t in targets),
    )

    return {
        "plan": plan,
        "worker_results": worker_results,
        "current_batch": [],
        "trace": trace,
    }
