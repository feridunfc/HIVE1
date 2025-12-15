from langgraph.graph import StateGraph, END
from core.graph_engine.state import NeuralState
from core.utils.logger import get_logger

# Agents
from agents.product_manager import ProductManager
from agents.tech_researcher import TechResearcher
from agents.system_architect import SystemArchitect
from agents.technical.dev_agent import DevAgent
from agents.technical.tester_agent import TesterAgent
from agents.technical.test_auditor_agent import TestAuditorAgent  # <--- YENİ BEKÇİ
from agents.cognitive.supervisor_agent import SupervisorAgent
from core.graph_engine.step_router import StepRouter
from core.memory.archivist import Archivist

logger = get_logger("WorkflowEngine")


class WorkflowEngine:
    """
    Workflow Engine v2.3 (Authority & Audit Edition)
    Features:
    - Auditor Gatekeeper (Dev -> Auditor -> Tester)
    - Strict Error Recovery Loop
    - Strategic Memory & Learning
    """

    def __init__(self):
        self.graph = StateGraph(NeuralState)
        self.step_router = StepRouter()
        self.archivist = Archivist()

        # Agents Initialization
        self.supervisor = SupervisorAgent()
        self.researcher = TechResearcher()
        self.architect = SystemArchitect()
        self.developer = DevAgent()
        self.tester = TesterAgent()
        self.auditor = TestAuditorAgent()  # <--- YENİ

        self._build_graph()

    def _build_graph(self):
        # Nodes
        self.graph.add_node("supervisor", self._run_supervisor)
        self.graph.add_node("orchestrator", self._run_orchestrator)
        self.graph.add_node("research", self._run_researcher)
        self.graph.add_node("architect", self._run_architect)
        self.graph.add_node("developer", self._run_developer)
        self.graph.add_node("tester", self._run_tester)
        self.graph.add_node("auditor", self._run_auditor)

        # Edges
        self.graph.set_entry_point("supervisor")
        self.graph.add_edge("supervisor", "orchestrator")
        self.graph.add_edge("research", "orchestrator")
        self.graph.add_edge("architect", "orchestrator")
        self.graph.add_edge("tester", "orchestrator")

        # 🔥 ZORUNLU YOL: Developer -> Auditor
        self.graph.add_edge("developer", "auditor")

        # Conditional Edges
        self.graph.add_conditional_edges(
            "orchestrator",
            self._route_next_step,
            {
                "research": "research",
                "architect": "architect",
                "developer": "developer",  # Orchestrator buraya yollar
                "tester": "tester",
                "supervisor": "supervisor",
                "end": END
            }
        )

        self.graph.add_conditional_edges(
            "auditor",
            self._route_audit_result,
            {
                "approved": "tester",
                "rejected": "developer"
            }
        )

        self.compiled_graph = self.graph.compile()

    # --- NODE RUNNERS ---

    async def _run_supervisor(self, state: NeuralState):
        return await self.supervisor.execute(state)

    async def _run_orchestrator(self, state: NeuralState):
        return state

    async def _run_auditor(self, state: NeuralState):
        return await self.auditor.execute(state)

    # --- SAFE EXECUTORS (Index Guard) ---

    async def _safe_execute(self, agent, state: NeuralState):
        idx = state.get_artifact("current_step_index", 0)
        plan = state.get_artifact("execution_plan", [])

        if idx >= len(plan):
            return state

        state.goal = plan[idx]
        new_state = await agent.execute(state)

        # İlerleme Kontrolü (Happy Path vs Failure)
        auditor_verdict = new_state.get_artifact("auditor_verdict", {})
        test_results = new_state.get_artifact("test_results", {})

        # 1. Auditor Reddiyse -> İlerleme (Developer'a dönecek)
        if not auditor_verdict.get("approved", True):
            return new_state

        # 2. Test Başarısızsa -> İlerleme (Developer'a dönecek veya Loop)
        if agent.__class__.__name__ == "TesterAgent" and not test_results.get("success", False):
            return new_state

        # 3. Başarılıysa İlerle (Index Artır)
        # Not: DevAgent burada index artırmaz, çünkü Auditor'a gider.
        # Index artırma işi Tester başarılı olduğunda veya Research/Architect bitince yapılır.
        if agent.__class__.__name__ in ["TechResearcher", "SystemArchitect"]:
            new_state.add_artifact("current_step_index", idx + 1)

        elif agent.__class__.__name__ == "TesterAgent" and test_results.get("success"):
            new_state.add_artifact("current_step_index", idx + 1)

        return new_state

    async def _run_researcher(self, state: NeuralState):
        return await self._safe_execute(self.researcher, state)

    async def _run_architect(self, state: NeuralState):
        return await self._safe_execute(self.architect, state)

    async def _run_developer(self, state: NeuralState):
        return await self._safe_execute(self.developer, state)

    async def _run_tester(self, state: NeuralState):
        return await self._safe_execute(self.tester, state)

    # --- ROUTING LOGICS ---

    def _route_audit_result(self, state: NeuralState):
        """Auditor kararını uygula"""
        verdict = state.get_artifact("auditor_verdict", {})

        if verdict.get("approved"):
            logger.info("✅ Auditor Approved. Proceeding to Sandbox...")
            return "approved"  # -> tester
        else:
            logger.warning("👮 Auditor BLOCKED execution. Sending back to Developer.")
            return "rejected"  # -> developer

    async def _route_next_step(self, state: NeuralState):
        """Orchestrator Logic (Central Brain)"""

        # 1. HATA YÖNETİMİ (Tester Sonuçları)
        test_results = state.get_artifact("test_results", {})
        if test_results and not test_results.get("success"):
            error_type = test_results.get("error_type", "TECHNICAL")

            if error_type == "DOMAIN":
                logger.warning(f"🧠 DOMAIN ERROR Detected. Escalating to Supervisor.")
                state.add_artifact("supervisor_context",
                                   f"Domain Logic Failure: {test_results.get('error')}. Re-plan required.")
                state.add_artifact("plan_revision", state.get_artifact("plan_revision", 0) + 1)
                state.add_artifact("step_loop_count", 0)
                state.add_artifact("router_llm_count", 0)
                return "supervisor"
            else:
                logger.warning("🔧 TECHNICAL ERROR Detected. Routing back to Developer.")
                state.add_artifact("debug_feedback", f"Fix this technical error: {test_results.get('error')}")
                return "developer"

        # 2. SONSUZ DÖNGÜ KORUMASI (Loop Breaker)
        current_idx = state.get_artifact("current_step_index", 0)
        loop_counter = state.get_artifact("step_loop_count", 0)
        last_step_idx = state.get_artifact("last_processed_idx", -1)

        if current_idx == last_step_idx:
            loop_counter += 1
            state.add_artifact("step_loop_count", loop_counter)

            if loop_counter >= 3:
                logger.error(f"🚨 Infinite Loop Detected at step {current_idx}. Escalating...")
                state.add_artifact("supervisor_context",
                                   f"Stuck at step {current_idx}. Fix failed {loop_counter} times.")
                state.add_artifact("plan_revision", state.get_artifact("plan_revision", 0) + 1)
                state.add_artifact("step_loop_count", 0)
                return "supervisor"
        else:
            state.add_artifact("step_loop_count", 0)
            state.add_artifact("last_processed_idx", current_idx)

        # 3. NORMAL ROTA
        next_agent = await self.step_router.route_step(state)
        return next_agent

    async def run(self, initial_state: NeuralState):
        logger.info("🚀 Workflow 2.3 (With Auditor) Started")
        final_state = initial_state
        async for output in self.compiled_graph.astream(initial_state):
            for key, value in output.items():
                logger.debug(f"▶️ Node Completed: {key}")
                final_state = value

        # Learning Moment (Hafızaya Kayıt)
        test_results = final_state.get_artifact("test_results", {})
        plan = final_state.get_artifact("execution_plan", [])

        # Sadece başarıyla biten ve Auditor'dan geçmiş planları kaydet
        if test_results.get("success") and plan:
            # Kısa testleri veya gürültüyü elemek için basit bir filtre
            if len(plan) > 1:
                logger.info("🎓 Mission Accomplished. Memorizing strategy...")
                self.archivist.archive_success(final_state.goal, plan)

        logger.info("🏁 Workflow Finished")
        return final_state