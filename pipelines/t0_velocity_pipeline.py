import asyncio
from typing import Literal

from core.workflow.engine import WorkflowGraph
from core.graph_engine.state import NeuralState
from core.utils.logger import get_logger

# Agentlar
from agents.cognitive.product_agent import ProductAgent
from agents.cognitive.researcher_agent import ResearcherAgent
from agents.cognitive.architect_agent import ArchitectAgent
from agents.technical.dev_agent import DevAgent
from agents.technical.tester_agent import TesterAgent
from agents.technical.debugger_agent import DebuggerAgent

logger = get_logger("T0Pipeline")


class T0VelocityPipeline:
    """
    Enterprise T0 Pipeline:
    Plan -> Research -> Design -> Code -> Test <-> Fix (Max 3 Retries)
    """

    def __init__(self):
        self.graph = WorkflowGraph()

        # 1. Durakları Ekle
        self.graph.add_node("product", ProductAgent())
        self.graph.add_node("research", ResearcherAgent())
        self.graph.add_node("architect", ArchitectAgent())
        self.graph.add_node("developer", DevAgent())
        self.graph.add_node("tester", TesterAgent())
        self.graph.add_node("debugger", DebuggerAgent())

        # 2. Düz Akış
        self.graph.set_entry_point("product")
        self.graph.add_edge("product", "research")
        self.graph.add_edge("research", "architect")
        self.graph.add_edge("architect", "developer")
        self.graph.add_edge("developer", "tester")

        # 3. Akıllı Karar Mekanizması (SİGORTALI)
        def check_test_results(state: NeuralState) -> Literal["debugger", "end"]:
            # Test sonuçlarını al
            test_results = state.artifacts.get("test_results", {})

            # Başarılıysa bitir
            if test_results.get("success", False):
                logger.info("✅ Tests Passed! Pipeline Finishing.")
                return "end"

            # Başarısızsa Deneme Sayısını Kontrol Et
            current_retries = state.metadata.get("retry_count", 0)

            if current_retries >= 3:
                logger.error("🛑 Max Retries (3) Reached. Stopping Pipeline to prevent infinite loop.")
                return "end"

            # Sayacı artır ve Debugger'a git
            state.metadata["retry_count"] = current_retries + 1
            logger.warning(f"❌ Tests Failed! Routing to Debugger (Attempt {current_retries + 1}/3).")
            return "debugger"

        # Koşullu kenarı ekle
        self.graph.add_conditional_edges("tester", check_test_results)

        # Debugger düzeltirse tekrar Developer'a dön (Loop)
        self.graph.add_edge("debugger", "developer")

    async def run(self, goal: str) -> NeuralState:
        logger.info(f"🚀 T0 Velocity Pipeline Started: {goal}")
        # Başlangıçta retry sayacını sıfırla
        state = NeuralState(goal=goal, mode="t0", metadata={"retry_count": 0})
        return await self.graph.run(state)