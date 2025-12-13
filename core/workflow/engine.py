import json
import uuid
import os
from datetime import datetime
from core.graph_engine.state import NeuralState
from core.utils.logger import get_logger

logger = get_logger("WorkflowEngine")


class WorkflowEngine:
    """
    Executes the graph and manages state transitions.
    v2.0: Supports 'Blocked' outcome reporting.
    """

    def __init__(self):
        self.nodes = {}
        self.edges = {}
        self.conditional_edges = {}
        self.entry_point = ""

    def add_node(self, name, func):
        self.nodes[name] = func

    def set_entry_point(self, name):
        self.entry_point = name

    def add_edge(self, from_node, to_node):
        self.edges[from_node] = to_node

    def add_conditional_edges(self, from_node, condition_func, mapping):
        self.conditional_edges[from_node] = (condition_func, mapping)

    def _get_next_node(self, current_node, state):
        if current_node in self.conditional_edges:
            condition, mapping = self.conditional_edges[current_node]
            decision = condition(state)
            return mapping[decision]

        return self.edges.get(current_node, "end")

    def _save_metrics(self, state):
        # Basit metrik kaydı
        run_dir = state.get_artifact("run_dir")
        if run_dir:
            metrics_path = os.path.join(run_dir, "system_metrics.json")
            metrics = {
                "duration": "N/A",  # İleride hesaplanabilir
                "steps": len(state.history),
                "artifacts": list(state.artifacts.keys())
            }
            with open(metrics_path, "w") as f:
                json.dump(metrics, f, indent=2)
            print(f"📊 Metrics Saved: {metrics_path}")

    async def run(self, goal: str):
        logger.info(f"🚀 Workflow started at {self.entry_point}")

        state = NeuralState(goal=goal)
        current_node = self.entry_point

        while current_node != "end":
            logger.info(f"▶️ Executing Node: {current_node}")

            try:
                node_func = self.nodes[current_node]
                state = await node_func(state)
            except Exception as e:
                logger.error(f"❌ Error in node {current_node}: {e}")
                state.add_artifact("test_results", {
                    "success": False,
                    "error": str(e),
                    "summary": f"System Crash at {current_node}"
                })
                break

            next_node = self._get_next_node(current_node, state)

            if next_node == "end":
                logger.info(f"🔀 Conditional Route: {current_node} -> end")
                break

            logger.info(f"🔀 Conditional Route: {current_node} -> {next_node}")
            current_node = next_node

        # --- FİNAL RAPORLAMA (GÜNCELLENMİŞ) ---
        print("\n" + "=" * 50)

        test_results = state.get_artifact("test_results", {})

        # 1. Blocked (Refusal)
        if test_results.get("blocked", False):
            reason = test_results.get("summary", "Security Policy Violation")
            error_detail = test_results.get("output", "")
            print(f"🛑 RUN COMPLETED (BLOCKED)")
            print(f"Reason: {reason}")
            if error_detail:
                print(f"Details: {error_detail}")

        # 2. Success
        elif test_results.get("success", False):
            print(f"✨ RUN COMPLETED (SUCCESS)")

        # 3. Failure
        else:
            reason = test_results.get("summary", test_results.get("error", "Unknown Error"))
            print(f"❌ RUN COMPLETED (FAILURE)")
            print(f"Reason: {reason}")

        print("=" * 50)

        self._save_metrics(state)
        return state