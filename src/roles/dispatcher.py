"""Dispatcher:DAG 调度器。

解析子任务 DAG,无依赖子任务并行派发(asyncio.gather,见 worker_pool),
有依赖按拓扑序串行。本节点负责计算“就绪批次”,真正并行执行在 worker_pool 节点。
"""
from __future__ import annotations

from typing import Any

from ..state import AgentState, SubTask
from ..utils import log_step
from .base import BaseRole


class Dispatcher(BaseRole):
    name = "dispatcher"

    async def run(self, state: AgentState) -> dict[str, Any]:
        plan: list[SubTask] = list(state.get("plan", []))
        trace = list(state.get("trace", []))

        done_ids = {t["id"] for t in plan if t["status"] == "done"}

        # 就绪:pending 且所有依赖均 done
        ready = [
            t
            for t in plan
            if t["status"] == "pending" and all(d in done_ids for d in t["dependencies"])
        ]

        if ready:
            for t in ready:
                t["status"] = "running"
            batch_ids = [t["id"] for t in ready]
            log_step(trace, f"[Dispatcher] 派发批次 {batch_ids}(并行)")
            return {"plan": plan, "current_batch": batch_ids, "trace": trace}

        # 无就绪且无运行中 -> 全部完成
        running = [t for t in plan if t["status"] == "running"]
        if not running:
            log_step(trace, "[Dispatcher] 所有子任务完成,转交 Validator")
            return {
                "plan": plan,
                "current_batch": [],
                "trace": trace,
                "status": "validating",
            }

        # 仍有运行中(理论上 worker_pool 已同步完成,此分支兜底)
        log_step(trace, f"[Dispatcher] 等待 {len(running)} 个运行中任务")
        return {"plan": plan, "current_batch": [], "trace": trace}


def route_after_dispatcher(state: AgentState) -> str:
    """ConditionalEdge:有批次 -> worker_pool,否则 -> validator。"""
    if state.get("current_batch"):
        return "worker_pool"
    return "validator"
