"""Planner:任务分解为子任务 DAG。

注入长期记忆中检索到的历史成功案例,输出结构化子任务列表。
"""
from __future__ import annotations

from typing import Any

from ..state import AgentState, SubTask
from ..utils import extract_json, log_step
from ..memory.long_term import get_long_term_memory
from .base import BaseRole


class Planner(BaseRole):
    name = "planner"

    async def run(self, state: AgentState) -> dict[str, Any]:
        task = state["task"]
        scenario = state.get("scenario", "default")

        # 1. 从长期记忆检索相似案例
        cases: list[str] = []
        try:
            ltm = get_long_term_memory()
            cases = await ltm.query(task, k=3)
        except Exception as e:  # noqa: BLE001
            cases = []

        retrieved_block = (
            "\n\n".join(f"[历史案例 {i}]\n{c}" for i, c in enumerate(cases, 1))
            if cases
            else "(暂无相关历史案例)"
        )

        # 2. 可用工具清单
        enabled_tools = self.config.get_enabled_tools(scenario)
        tools_block = "\n".join(
            f"- {t['name']}: {t.get('description','')}" for t in enabled_tools
        ) or "(无工具)"

        # 3. 渲染 Prompt 并调用 LLM
        prompt = self.render(
            task=task,
            scenario=scenario,
            retrieved_cases=retrieved_block,
            available_tools=tools_block,
            max_subtasks=6,
        )
        raw = await self.run_llm(prompt, temperature=0.3)

        # 4. 解析子任务 DAG
        plan_data = extract_json(raw)
        plan: list[SubTask] = []
        if isinstance(plan_data, list):
            for i, item in enumerate(plan_data, 1):
                if not isinstance(item, dict):
                    continue
                sid = str(item.get("id", f"t{i}"))
                plan.append(
                    SubTask(
                        id=sid,
                        name=str(item.get("name", f"子任务{sid}")),
                        description=str(item.get("description", "")),
                        dependencies=[str(d) for d in item.get("dependencies", [])],
                        assigned_tool=str(item.get("assigned_tool", "") or ""),
                        status="pending",
                        result="",
                    )
                )

        if not plan:
            # 兜底:单任务
            plan.append(
                SubTask(
                    id="t1",
                    name="整体任务",
                    description=task,
                    dependencies=[],
                    assigned_tool="",
                    status="pending",
                    result="",
                )
            )

        trace = list(state.get("trace", []))
        log_step(trace, f"[Planner] 分解为 {len(plan)} 个子任务: {[t['id'] for t in plan]}")

        return {
            "plan": plan,
            "retrieved_cases": cases,
            "iteration": 0,
            "worker_results": [],
            "validation_report": {},
            "final_output": "",
            "current_batch": [],
            "trace": trace,
            "status": "running",
            "error": "",
        }
