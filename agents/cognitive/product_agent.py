from typing import Any
import json
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from skills.planning.prd_factory import PRDFactorySkill


class ProductAgent(BaseAgent):
    def __init__(self):
        config = AgentConfig(
            name="ProductManager",
            role="Technical Product Manager",
            goal="Transform vague user requests into structured Product Requirements Documents (PRD).",
            backstory="You are a veteran PM. You define feature sets, user stories, and technical stacks clearly.",
            tools=["prd_factory"]
        )
        super().__init__(config)
        # Skill'i yükle (KAS)
        self.prd_skill = PRDFactorySkill()

    async def _build_user_prompt(self, state: NeuralState) -> str:
        return f"""
        ANALYZE THIS GOAL: "{state.goal}"

        Generate a JSON object containing:
        1. "summary": Executive summary.
        2. "user_stories": List of objects {{"role": "...", "action": "...", "benefit": "..."}}.
        3. "requirements": List of functional requirements.
        4. "tech_stack": Recommended stack (Python/FastAPI/React etc.).
        5. "api_endpoints": Draft list of endpoints.
        6. "database_schema": Description of data models.

        RETURN ONLY JSON.
        """

    async def _process_response(self, response: Any, state: NeuralState) -> str:
        content = getattr(response, "content", "{}")

        # 1. LLM çıktısını parse et (Karar Mekanizması)
        try:
            # JSON temizliği (Markdown block varsa kaldır)
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            data = json.loads(content)
        except json.JSONDecodeError:
            # Fallback
            data = {"summary": content, "requirements": ["Parse error - manual review needed"]}

        # 2. Skill'i Kullan (Kas Gücü)
        prd_text = self.prd_skill.generate_prd_structure(
            project_name=f"Project_{state.run_id[:8]}",
            context=data
        )

        # 3. Artifact Olarak Kaydet (State'e işle)
        state.add_artifact("prd_content", prd_text)
        state.add_artifact("tech_stack", data.get("tech_stack", "Unknown"))

        return f"PRD Generated successfully ({len(prd_text)} chars). Ready for Architect."
# ProductAgent placeholder
