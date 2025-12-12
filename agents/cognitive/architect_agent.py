from typing import Any
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from skills.visualization.diagram_generator import DiagramGeneratorSkill


class ArchitectAgent(BaseAgent):
    def __init__(self):
        config = AgentConfig(
            name="SystemArchitect",
            role="Senior Solutions Architect",
            goal="Design robust system architecture based on PRD and visualize it with diagrams.",
            backstory="You design scalable systems. You communicate via diagrams (Mermaid.js).",
            tools=["diagram_generator"]
        )
        super().__init__(config)
        # Skill'i yükle (KAS)
        self.diagram_skill = DiagramGeneratorSkill()

    async def _build_user_prompt(self, state: NeuralState) -> str:
        # Önceki ajanın ürettiği PRD'yi al
        prd = state.artifacts.get("prd_content", "No PRD Found.")

        return f"""
        REVIEW THIS PRD:
        {prd[:3000]}... (truncated)

        TASK:
        Create a Mermaid.js 'sequenceDiagram' showing the high-level flow of this system.
        Focus on the interactions between User, API, Database, and External Services.

        RETURN ONLY THE MERMAID CODE BLOCK.
        """

    async def _process_response(self, response: Any, state: NeuralState) -> str:
        content = getattr(response, "content", "")

        # 1. Mermaid Kodunu Ayıkla
        mermaid_code = content
        if "```mermaid" in content:
            mermaid_code = content.split("```mermaid")[1].split("```")[0].strip()
        elif "```" in content:
            mermaid_code = content.split("```")[1].strip()
        else:
            mermaid_code = content  # Deneme

        # 2. Skill'i Kullan (Validation & Self-Heal)
        final_diagram = self.diagram_skill.generate_diagram("sequenceDiagram", mermaid_code)

        # 3. Artifact Kaydet
        state.add_artifact("architecture_diagram", final_diagram)

        return f"Architecture diagram generated and validated. Ready for Developers."