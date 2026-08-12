"""Validator:校验 Worker 产出。

依据 YAML 校验规则,用 LLM 对完整性、准确性、结构合理性打分;
不通过且未达最大迭代次数时,将不合格子任务置回 pending 触发修订。
"""
from __future__ import annotations

from typing import Any

from ..state import AgentState, SubTask
from ..utils import extract_json, log_step
from .base import BaseRole

MAX_ITERATIONS = 2


class Validator(BaseRole):
    name = "validator"

    async def run(self, state: AgentState) -> dict[str, Any]:
        plan: list[SubTask] = list(state.get("plan", []))
        results = list(state.get("worker_results", []))
        iteration = int(state.get("iteration", 0))
        scenario = state.get("scenario", "default")
        trace = list(state.get("trace", []))

        rules = self.config.get_validation_rules(scenario)
        rules_block = "\n".join(f"- {k}: {v}" for k, v in rules.items()) or "(无显式规则)"

        results_block = "\n\n".join(
            f"[{r['subtask_id']}] {r['subtask_name']}\n{r['result'][:1500]}"
            for r in results
        ) or "(无结果)"

        prompt = self.render(
            task=state["task"],
            scenario=scenario,
            results=results_block,
            rules=rules_block,
        )
        raw = await self.run_llm(prompt, temperature=0.2)

        report_data = extract_json(raw) or {}
        passed = bool(report_data.get("passed", False))
        scores = report_data.get("scores", {})
        issues = report_data.get("issues", [])
        failed_ids = [str(x) for x in report_data.get("failed_subtasks", [])]

        report = {
            "passed": passed,
            "scores": scores,
            "issues": issues,
            "failed_subtasks": failed_ids,
            "iteration": iteration,
        }
        log_step(
            trace,
            f"[Validator] passed={passed} scores={scores} issues={len(issues)} iter={iteration}",
        )

        # 修订:将不合格子任务置回 pending
        if not passed and iteration < MAX_ITERATIONS and failed_ids:
            for t in plan:
                if t["id"] in failed_ids:
                    t["status"] = "pending"
                    t["result"] = ""
            log_step(trace, f"[Validator] 触发修订,重置子任务 {failed_ids}")
            return {
                "plan": plan,
                "validation_report": report,
                "iteration": iteration + 1,
                "trace": trace,
                "status": "running",
            }

        return {
            "plan": plan,
            "validation_report": report,
            "iteration": iteration,
            "trace": trace,
            "status": "aggregating" if passed else "aggregating",
        }


def route_after_validator(state: AgentState) -> str:
    """ConditionalEdge:通过或达上限 -> aggregator,否则 -> dispatcher 修订。"""
    report = state.get("validation_report", {})
    iteration = int(state.get("iteration", 0))
    if not report.get("passed", False) and iteration < MAX_ITERATIONS and report.get(
        "failed_subtasks"
    ):
        return "dispatcher"
    return "aggregator"
