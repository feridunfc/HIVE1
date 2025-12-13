from core.workflow.engine import WorkflowEngine
from core.graph_engine.nodes import (
    product_manager_node,
    tech_researcher_node,
    system_architect_node,
    dev_agent_node,
    tester_agent_node,
    debugger_agent_node
)


class T0VelocityPipeline:
    """
    T0 Pipeline: Product -> Research -> Architect -> Dev -> Tester -> (Debugger loop) -> End
    Optimized for Speed & Code Generation.
    Includes 'Refusal Awareness' to prevent infinite security loops.
    """

    def __init__(self):
        self.engine = WorkflowEngine()
        self._build_graph()

    def _build_graph(self):
        # 1. Node'ları Ekle
        self.engine.add_node("product", product_manager_node)
        self.engine.add_node("research", tech_researcher_node)
        self.engine.add_node("architect", system_architect_node)
        self.engine.add_node("developer", dev_agent_node)
        self.engine.add_node("tester", tester_agent_node)
        self.engine.add_node("debugger", debugger_agent_node)

        # 2. Akışı Tanımla
        self.engine.set_entry_point("product")
        self.engine.add_edge("product", "research")
        self.engine.add_edge("research", "architect")
        self.engine.add_edge("architect", "developer")
        self.engine.add_edge("developer", "tester")

        # 3. Koşullu Yönlendirme (Smart Routing)
        self.engine.add_conditional_edges(
            "tester",
            self.should_debug,
            {
                "debugger": "debugger",
                "end": "end"
            }
        )

        self.engine.add_edge("debugger", "developer")

    def should_debug(self, state):
        """
        ROUTING LOGIC:
        1. SUCCESS -> End
        2. BLOCKED (Security/Policy) -> End (DO NOT DEBUG)
        3. FAILURE (Bug) -> Debugger (Retry Loop)
        """
        results = state.get_artifact("test_results", {})

        # A. Başarı Durumu
        if results.get("success", False):
            return "end"

        # B. Güvenlik Engeli (YENİ - Sonsuz döngü kesici)
        if results.get("blocked", False):
            return "end"

        # C. Hata Durumu (Debug edilebilir)
        retries = state.get_artifact("retry_count", 0)
        if retries < 3:
            state.add_artifact("retry_count", retries + 1)
            return "debugger"

        return "end"

    # --- KRİTİK DÜZELTME BURADA ---
    async def run(self, goal: str, **kwargs):  # **kwargs ekledik ki run_manager hatası vermesin
        return await self.engine.run(goal)