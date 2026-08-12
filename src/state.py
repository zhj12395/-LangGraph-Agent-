"""全局共享 State 定义。

所有角色通过 TypedDict 共享状态,LangGraph 节点读写该状态完成协同。
"""
from __future__ import annotations

from typing import Any, TypedDict


class SubTask(TypedDict):
    """子任务节点,构成 DAG。"""

    id: str
    name: str
    description: str
    # 依赖的子任务 id 列表(前置条件)
    dependencies: list[str]
    # 该子任务建议使用的工具名
    assigned_tool: str
    # pending | running | done | failed
    status: str
    # 执行结果文本
    result: str


class AgentState(TypedDict):
    """Agent 间共享的全局状态。"""

    # 原始用户任务
    task: str
    # 场景名称(对应 config/scenarios 下的一个 yaml)
    scenario: str
    # Planner 拆解出的子任务 DAG
    plan: list[SubTask]
    # 短期工作记忆(会话级):中间推理步骤、工具调用结果
    memory_short: dict[str, Any]
    # 从长期记忆库检索到的历史成功案例
    retrieved_cases: list[str]
    # 当前批次中待执行的子任务 id(由 Dispatcher 写入)
    current_batch: list[str]
    # 所有 Worker 产出的结果
    worker_results: list[dict[str, Any]]
    # Validator 校验报告
    validation_report: dict[str, Any]
    # Aggregator 最终输出
    final_output: str
    # 修订循环计数
    iteration: int
    # running | validating | done | failed
    status: str
    error: str
    # 执行轨迹日志
    trace: list[str]
