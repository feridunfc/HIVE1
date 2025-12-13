from core.llm.router import LLMRouter
from core.utils.logger import get_logger
import uuid

logger = get_logger("Skill.PRDFactory")


class PRDFactory:
    def __init__(self):
        self.router = LLMRouter()

    async def generate_prd(self, goal: str) -> str:
        project_id = str(uuid.uuid4())[:8]
        logger.info(f"Generating PRD for: Project_{project_id}")

        # Basit bir Mock PRD veya LLM çağrısı
        # (Şimdilik LLM Router kullanmadan hızlıca string dönüyoruz ki import karmaşası olmasın)
        return f"""
        # Product Requirement Document (PRD)
        ## Project: {goal}
        ## ID: {project_id}

        ### 1. Overview
        The system needs to execute the user goal: {goal}.

        ### 2. Requirements
        - Must be written in Python.
        - Must follow security guidelines.
        - Must execute successfully.

        ### 3. Tech Stack
        - Python 3.9+
        - Standard Libraries
        """