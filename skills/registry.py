from typing import Dict, Any
from core.utils.logger import get_logger

logger = get_logger("SkillRegistry")

class SkillRegistry:
    _instance = None
    _skills: Dict[str, Dict[str, Any]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SkillRegistry, cls).__new__(cls)
            cls._instance._initialize_skills()
        return cls._instance

    def _initialize_skills(self):
        """
        Register skills.
        """
        logger.info("🔧 Initializing Skill Registry...")

        # 1. Sandbox Runner
        try:
            from skills.code_exec.sandbox_runner import SandboxRunner
            self.register("sandbox_runner", SandboxRunner(), safe=True)
        except ImportError:
            logger.error("❌ Critical: SandboxRunner missing")

        # 2. Diagram Generator
        try:
            from skills.design.diagram_generator import DiagramGenerator
            self.register("diagram_generator", DiagramGenerator(), safe=True)
        except ImportError:
            logger.warning("⚠️ DiagramGenerator missing")

        # 3. Advanced Research (SENİN KODUN)
        try:
            from skills.research.advanced_research import AdvancedResearchSkill
            # 'google_search' yerine 'research_skill' adıyla kaydediyoruz
            self.register("research_skill", AdvancedResearchSkill(), safe=True)
        except ImportError as e:
            logger.warning(f"⚠️ AdvancedResearchSkill missing: {e}")

    def register(self, name: str, skill_instance: Any, safe: bool = True):
        self._skills[name] = {
            "instance": skill_instance,
            "safe": safe
        }
        logger.debug(f"Skill registered: {name}")

    def get(self, name: str, require_safe: bool = False) -> Any:
        skill_data = self._skills.get(name)
        if not skill_data:
            raise ValueError(f"Skill '{name}' is not registered.")
        return skill_data["instance"]

registry = SkillRegistry()