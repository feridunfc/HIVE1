from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from skills.registry import registry


class TechResearcher(BaseAgent):
    """
    Tech Researcher Agent v2.0
    - Inherits from BaseAgent (Retry & Telemetry)
    - Uses SkillRegistry for AdvancedResearch
    """

    def __init__(self):
        config = AgentConfig(
            name="TechResearcher",
            role="R&D Specialist",
            goal="Validate technical feasibility and find best libraries via Deep Research.",
            tools=["research_skill"]
        )
        super().__init__(config)

        # Skill'i Registry'den güvenli şekilde çekiyoruz
        self.research_skill = registry.get("research_skill")

    async def _execute_core(self, state: NeuralState) -> NeuralState:
        # 1. Hedefi Belirle
        goal = state.goal
        self.logger.info(f"🔎 Researching Tech Stack for: {goal}")

        # 2. Skill'i Çalıştır (AdvancedResearchSkill.run metodu)
        # Not: AdvancedResearchSkill 'run' metodu (query, depth) alıyor
        try:
            findings = await self.research_skill.run(goal, depth=3)

            # Sonucu işle
            if findings and findings.get("data"):
                summary = f"Found {findings['sources_count']} sources. Top result: {findings['data'][0]['title']}"
            else:
                summary = "No detailed results found, relying on internal knowledge."

            self.logger.info(f"✅ Research Complete: {summary}")

            # 3. State'e Kaydet
            state.add_artifact("research_findings", findings)

        except Exception as e:
            self.logger.error(f"⚠️ Research failed: {e}")
            # Hata olsa bile state'i patlatma, boş veriyle devam et
            state.add_artifact("research_findings", {"error": str(e)})

        return state