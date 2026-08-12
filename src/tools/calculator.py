"""计算器工具:安全数学表达式求值。"""
from __future__ import annotations

import ast
import operator as op
from typing import Any

# 允许的运算符
_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
    ast.FloorDiv: op.floordiv,
}


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError(f"不支持的表达式: {ast.dump(node)}")


async def calculator(args: dict[str, Any]) -> str:
    expr = args.get("expr", "").strip()
    if not expr:
        return "[calculator] 缺少 expr 参数"
    try:
        result = _eval(ast.parse(expr, mode="eval"))
        return f"{expr} = {result}"
    except Exception as e:  # noqa: BLE001
        return f"[calculator] 求值失败: {e}"
