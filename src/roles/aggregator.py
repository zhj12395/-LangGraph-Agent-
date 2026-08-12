"""Aggregator:汇总所有 Worker 结果为最终输出,并写入长期记忆。"""
from __future__ import annotations

from typing import Any

from ..state import AgentState
from ..memory.long_term import get_long_term_memory
from ..utils import log_step
from .base import BaseRole


class Aggregator(BaseRole):
    name = "aggregator"

    async def run(self, state: AgentState) -> dict[str, Any]:
        results = list(state.get("worker_results", []))
        scenario = state.get("scenario", "default")
        report = state.get("validation_report", {})
        trace = list(state.get("trace", []))

        results_block = "\n\n".join(
            f"## {r['subtask_name']}\n{r['result']}" for r in results
        ) or "(无子任务结果)"

        prompt = self.render(
            task=state["task"],
            scenario=scenario,
            results=results_block,
            scores=report.get("scores", {}),
        )
        final = await self.run_llm(prompt, temperature=0.5)

        log_step(trace, f"[Aggregator] 生成最终输出({len(final)} 字符)")

        # 写入长期记忆:成功案例的完整推理路径
        try:
            ltm = get_long_term_memory()
            case_text = (
                f"任务: {state['task']}\n场景: {scenario}\n\n"
                f"子任务与结果:\n{results_block}\n\n最终输出:\n{final}"
            )
            await ltm.add(case_text, metadata={"scenario": scenario, "task": state["task"]})
            log_step(trace, "[Aggregator] 已写入长期知识库")
        except Exception as e:  # noqa: BLE001
            log_step(trace, f"[Aggregator] 写入长期记忆失败: {e}")

        return {
            "final_output": final,
            "trace": trace,
            "status": "done",
        }
