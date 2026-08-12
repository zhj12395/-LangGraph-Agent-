"""配置加载器:YAML 驱动的插件化设计。

加载内容:
- config/prompts/*.yaml        各角色 Prompt 模板
- config/tools.yaml            工具集声明
- config/validation_rules.yaml 校验规则
- config/scenarios/*.yaml      场景配置(Prompt/工具/规则的热替换入口)
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Config:
    """集中加载并缓存 YAML 配置,支持 reload 实现热替换。"""

    def __init__(self, config_dir: Path | str | None = None) -> None:
        self.config_dir = Path(config_dir) if config_dir else CONFIG_DIR
        self.prompts: dict[str, dict[str, Any]] = {}
        self.tools: dict[str, Any] = {}
        self.validation_rules: dict[str, Any] = {}
        self.scenarios: dict[str, dict[str, Any]] = {}
        self.reload()

    def reload(self) -> None:
        """重新读取所有 YAML,实现热替换。"""
        prompts_dir = self.config_dir / "prompts"
        self.prompts = {}
        if prompts_dir.exists():
            for p in prompts_dir.glob("*.yaml"):
                self.prompts[p.stem] = _load_yaml(p)

        self.tools = _load_yaml(self.config_dir / "tools.yaml")
        self.validation_rules = _load_yaml(self.config_dir / "validation_rules.yaml")

        scenarios_dir = self.config_dir / "scenarios"
        self.scenarios = {}
        if scenarios_dir.exists():
            for s in scenarios_dir.glob("*.yaml"):
                self.scenarios[s.stem] = _load_yaml(s)

    # --- Prompt ---
    def get_prompt(self, role: str) -> dict[str, Any]:
        """获取角色 Prompt 模板(system / user 模板)。"""
        if role not in self.prompts:
            raise KeyError(f"Prompt 模板未找到: {role}")
        return self.prompts[role]

    def render_prompt(self, role: str, template_key: str = "user_template", **vars) -> str:
        """渲染 Prompt 模板,使用 {var} 占位符。"""
        tpl = self.get_prompt(role).get(template_key, "")
        # 同时注入 vars 与角色定义的默认变量
        defaults = self.get_prompt(role).get("variables", {}) or {}
        merged = {**defaults, **vars}
        return tpl.format(**merged)

    # --- Tools ---
    def get_tool_config(self, tool_name: str) -> dict[str, Any]:
        for t in self.tools.get("tools", []):
            if t.get("name") == tool_name:
                return t
        return {}

    def get_enabled_tools(self, scenario: str | None = None) -> list[dict[str, Any]]:
        """获取启用的工具列表,可被场景配置覆盖。"""
        if scenario and scenario in self.scenarios:
            enabled = self.scenarios[scenario].get("tools", [])
            return [t for t in self.tools.get("tools", []) if t.get("name") in enabled]
        return [t for t in self.tools.get("tools", []) if t.get("enabled", True)]

    # --- Validation ---
    def get_validation_rules(self, scenario: str | None = None) -> dict[str, Any]:
        base = self.validation_rules
        if scenario and scenario in self.scenarios:
            override = self.scenarios[scenario].get("validation", {})
            if override:
                merged = {**base, **override}
                return merged
        return base

    # --- Scenario ---
    def get_scenario(self, scenario: str) -> dict[str, Any]:
        if scenario not in self.scenarios:
            raise KeyError(f"场景未找到: {scenario},可用: {list(self.scenarios)}")
        return self.scenarios[scenario]


_config: Config | None = None


def get_config() -> Config:
    global _config
    if _config is None:
        _config = Config()
    return _config
