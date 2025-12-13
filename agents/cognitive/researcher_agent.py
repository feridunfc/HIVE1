# from agents.base.base_agent import BaseAgent, AgentConfig
# from core.graph_engine.state import NeuralState
# from skills.web.advanced_research import AdvancedResearchSkill
#
#
# class ResearcherAgent(BaseAgent):
#     def __init__(self):
#         config = AgentConfig(
#             name="TechResearcher",
#             role="R&D Specialist",
#             goal="Validate technical feasibility and find best libraries/tools for the PRD.",
#             backstory="You check documentation and GitHub to ensure the stack is up-to-date.",
#             tools=["advanced_research"]
#         )
#         super().__init__(config)
#         self.research_skill = AdvancedResearchSkill()
#
#     async def _build_user_prompt(self, state: NeuralState) -> str:
#         # ProductAgent'ın ürettiği PRD'yi al
#         tech_stack = state.artifacts.get("tech_stack", "python")
#         summary = state.artifacts.get("prd_content", "")[:500]
#
#         return f"""
#         CONTEXT: {summary}
#         TARGET STACK: {tech_stack}
#
#         TASK:
#         1. Identify the most critical library or tool needed for this project.
#         2. Formulate a search query to find its latest documentation or "best practices".
#         3. OUTPUT FORMAT: Just return the search query (e.g., "SEARCH: best python library for vector db").
#         """
#
#     async def _process_response(self, response, state: NeuralState) -> str:
#         content = getattr(response, "content", "")
#
#         if "SEARCH:" in content:
#             query = content.split("SEARCH:")[1].split("\n")[0].strip()
#
#             # Skill ile gerçek arama yap
#             results = await self.research_skill.run(query)
#
#             # Sonuçları özetle
#             summary = "\n".join([f"- {d['title']}: {d['url']}" for d in results.get('data', [])[:3]])
#
#             state.add_artifact("research_findings", summary)
#             return f"Research complete on '{query}'. Found sources:\n{summary}"
#
#         return "No specific research needed based on context."
#


from core.utils.logger import get_logger
from core.graph_engine.state import NeuralState
# LLM Router veya Node importlarını kaldırıyoruz
from skills.research.advanced_research import AdvancedResearch

logger = get_logger("Agent.TechResearcher")


class TechResearcher:
    """
    Tech Researcher Agent:
    - Analyzes the PRD.
    - Searches for libraries/tools.
    - Decides the Tech Stack.
    """

    def __init__(self):
        self.research_skill = AdvancedResearch()

    async def execute(self, state: NeuralState) -> NeuralState:
        logger.info("Starting agent execution")

        goal = state.goal
        # Skill kullanarak araştırma yap
        logger.info(f"Researching tech stack for: {goal}")
        findings = await self.research_skill.research(goal)

        state.add_artifact("research_findings", findings)

        logger.info("Agent execution finished")
        return state