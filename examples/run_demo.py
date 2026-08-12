"""示例运行器:端到端运行多角色协同任务。

用法:
    python examples/run_demo.py tech_doc_generation "生成一份 LangChain 工具调用机制的技术文档"
    python examples/run_demo.py industry_research "调研 2026 年中国新能源汽车行业现状"
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# 确保可导入 src
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.graph import run_task


async def main(scenario: str, task: str) -> None:
    print(f"=== 场景: {scenario} ===")
    print(f"=== 任务: {task} ===\n")

    result = await run_task(task, scenario)

    print("\n" + "=" * 60)
    print("执行轨迹:")
    for line in result.get("trace", []):
        print("  " + line)

    print("\n" + "=" * 60)
    print("校验报告:")
    print(result.get("validation_report", {}))

    print("\n" + "=" * 60)
    print("最终输出:")
    print(result.get("final_output", "(空)"))

    # 持久化输出
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{scenario}_output.md"
    out_file.write_text(result.get("final_output", ""), encoding="utf-8")
    print(f"\n输出已保存到: {out_file}")


if __name__ == "__main__":
    scenario = sys.argv[1] if len(sys.argv) > 1 else "tech_doc_generation"
    task = (
        sys.argv[2]
        if len(sys.argv) > 2
        else "生成一份关于 LangChain Tool Calling 机制的技术文档,包含原理、用法与代码示例"
    )
    asyncio.run(main(scenario, task))
