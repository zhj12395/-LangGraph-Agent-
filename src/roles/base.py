"""角色基类。"""
from __future__ import annotations

from ..config import get_config
from ..llm import ainvoke_llm


class BaseRole:
    """所有角色共享的能力:加载 YAML Prompt、调用 LLM。"""

    name: str = "base"

    def __init__(self) -> None:
        self.config = get_config()

    def render(self, template_key: str = "user_template", **vars) -> str:
        return self.config.render_prompt(self.name, template_key, **vars)

    def system(self) -> str | None:
        return self.config.get_prompt(self.name).get("system")

    async def run_llm(self, prompt: str, temperature: float | None = None) -> str:
        return await ainvoke_llm(prompt, system=self.system(), temperature=temperature)
