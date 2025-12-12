import asyncio
from core.graph_engine.state import NeuralState
from core.workflow.engine import WorkflowGraph
from core.utils.logger import get_logger

# Agentlarımızı import ediyoruz
from agents.cognitive.product_agent import ProductAgent
from agents.cognitive.architect_agent import ArchitectAgent

logger = get_logger("CognitivePipeline")


class CognitiveDesignPipeline:
    """
    T0 Pipeline'ın 'Düşünen' (Cognitive) kısmıdır.
    Kullanıcı fikrini alır -> PRD üretir -> Mimariyi çizer.
    Bunu 'WorkflowGraph' (LangGraph benzeri motor) ile yönetir.
    """

    def __init__(self):
        # 1. Grafiği Başlat
        self.graph = WorkflowGraph()

        # 2. Agentları Hazırla
        self.product_agent = ProductAgent()
        self.architect_agent = ArchitectAgent()

        # 3. Node'ları Ekle (Her agent bir duraktır)
        self.graph.add_node("planner", self.product_agent)  # execute metodu otomatik çağrılır
        self.graph.add_node("architect", self.architect_agent)

        # 4. Akışı Bağla (Edge'ler)
        self.graph.set_entry_point("planner")  # Başlangıç: Product Manager
        self.graph.add_edge("planner", "architect")  # Sonra: Architect
        # Architect son duraktır, buradan çıkış yapılır.

    async def run(self, goal: str) -> NeuralState:
        logger.info(f"🚀 Starting Cognitive Design Pipeline for: {goal}")

        # State'i başlat
        initial_state = NeuralState(goal=goal)

        # Grafiği çalıştır (Otomatik pilot)
        final_state = await self.graph.run(initial_state)

        logger.info("✅ Cognitive Design Pipeline Completed")
        return final_state


# --- TEST KISMI (Doğrudan çalıştırmak için) ---
if __name__ == "__main__":
    async def demo():
        pipeline = CognitiveDesignPipeline()

        # Zor bir görev verelim
        goal = "I need a scalable e-commerce backend with microservices for inventory and payment."

        state = await pipeline.run(goal)

        # Sonuçları göster
        print("\n" + "=" * 50)
        print("🎯 FINAL ARTIFACTS")
        print("=" * 50)

        if "prd_content" in state.artifacts:
            print(f"\n📄 PRD (Summary):\n{state.artifacts['prd_content'][:300]}...\n")

        if "architecture_diagram" in state.artifacts:
            print(f"\n📐 Architecture (Mermaid):\n{state.artifacts['architecture_diagram']}\n")


    asyncio.run(demo())