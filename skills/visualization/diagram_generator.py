from typing import Dict, Any, Optional
from core.utils.logger import get_logger

logger = get_logger("Skill.DiagramGenerator")


class DiagramGeneratorSkill:
    """
    Generates and validates Mermaid.js diagrams.
    Supports: Flowcharts, Sequence Diagrams, ER Diagrams, Class Diagrams.
    """

    def generate_diagram(self, diagram_type: str, content: str) -> str:
        """
        Wraps content in Mermaid syntax block.
        """
        logger.info(f"Generating {diagram_type} diagram")

        chart = f"mermaid\n{diagram_type}\n{content}\n"

        if self._validate_syntax(chart):
            return chart
        else:
            return self._attempt_self_heal(chart)

    def _validate_syntax(self, mermaid_code: str) -> bool:
        """
        Basic syntax check for Mermaid.
        """
        # 1. Check for empty blocks
        if "{}" in mermaid_code:
            return False

        # 2. Check for matching brackets (Basit seviye)
        if mermaid_code.count("{") != mermaid_code.count("}"):
            return False

        return True

    def _attempt_self_heal(self, broken_code: str) -> str:
        """
        Fixes common Mermaid syntax errors automatically.
        """
        logger.warning("🚑 Attempting to heal broken Mermaid diagram...")
        healed_code = broken_code

        # Fix: Kapanmamış parantezleri kapat
        open_sq = healed_code.count("[")
        close_sq = healed_code.count("]")
        if open_sq > close_sq:
            healed_code += "]" * (open_sq - close_sq)

        return healed_code
# DiagramGeneratorSkill placeholder
