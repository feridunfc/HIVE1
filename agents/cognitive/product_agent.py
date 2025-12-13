from core.utils.logger import get_logger
from core.llm.router import LLMRouter
from core.graph_engine.state import NeuralState
from skills.planning.prd_factory import PRDFactory

logger = get_logger("Agent.ProductManager")


class ProductManager:
    """
    Product Manager Agent:
    - Analyzes the goal.
    - Creates a PRD (Product Requirement Document).
    - Defines the scope.
    """

    def __init__(self):
        self.router = LLMRouter()
        self.prd_factory = PRDFactory()

    async def execute(self, state: NeuralState) -> NeuralState:
        logger.info("Starting agent execution")

        # 1. PRD Oluştur (Skill Kullanarak)
        logger.info(f"Generating PRD for goal: {state.goal}")
        prd = await self.prd_factory.generate_prd(state.goal)

        # 2. State'i Güncelle
        state.add_artifact("prd_content", prd)
        state.add_artifact("tech_stack", ["Python", "Docker", "FastAPI"])  # Varsayılan stack

        logger.info("Agent execution finished")
        return state