"""LangGraph 图构建:Planner → Dispatcher → Worker×N → Validator → Aggregator。

利用 ConditionalEdge 实现按状态条件分支路由:
- Dispatcher 后:有就绪批次 -> worker_pool,否则 -> validator
- Worker 后:回到 Dispatcher 取下一批次(拓扑串行)
- Validator 后:通过或达上限 -> aggregator,否则 -> dispatcher 修订
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import StateGraph, START, END

from .state import AgentState
from .roles.planner import Planner
from .roles.dispatcher import Dispatcher, route_after_dispatcher
from .roles.worker import worker_pool_node
from .roles.validator import Validator, route_after_validator
from .roles.aggregator import Aggregator


def _wrap(role):
    async def node(state: AgentState) -> dict[str, Any]:
        return await role.run(state)

    return node


def build_graph():
    planner = Planner()
    dispatcher = Dispatcher()
    validator = Validator()
    aggregator = Aggregator()

    graph = StateGraph(AgentState)

    graph.add_node("planner", _wrap(planner))
    graph.add_node("dispatcher", _wrap(dispatcher))
    graph.add_node("worker_pool", worker_pool_node)
    graph.add_node("validator", _wrap(validator))
    graph.add_node("aggregator", _wrap(aggregator))

    # 主链路
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "dispatcher")

    # 条件分支:Dispatcher -> worker_pool | validator
    graph.add_conditional_edges(
        "dispatcher",
        route_after_dispatcher,
        {"worker_pool": "worker_pool", "validator": "validator"},
    )

    # Worker 执行完回到 Dispatcher 取下一批次(实现拓扑串行)
    graph.add_edge("worker_pool", "dispatcher")

    # 条件分支:Validator -> aggregator | dispatcher(修订)
    graph.add_conditional_edges(
        "validator",
        route_after_validator,
        {"aggregator": "aggregator", "dispatcher": "dispatcher"},
    )

    graph.add_edge("aggregator", END)

    return graph.compile()


def initial_state(task: str, scenario: str = "default") -> AgentState:
    return {
        "task": task,
        "scenario": scenario,
        "plan": [],
        "memory_short": {},
        "retrieved_cases": [],
        "current_batch": [],
        "worker_results": [],
        "validation_report": {},
        "final_output": "",
        "iteration": 0,
        "status": "running",
        "error": "",
        "trace": [],
    }


async def run_task(task: str, scenario: str = "default") -> dict[str, Any]:
    """运行完整任务,返回最终状态。"""
    app = build_graph()
    result = await app.ainvoke(initial_state(task, scenario))
    return result
