from typing import Dict
from core.utils.logger import get_logger
from core.graph_engine.state import NeuralState
from core.llm.router import LLMRouter

logger = get_logger("StepRouter")


class StepRouter:
    """
    Orchestration Logic with Safety Rails.
    Features: Keyword Routing (Fast) + LLM Routing (Smart) + Rate Limiting (Safe)
    """

    def __init__(self):
        self.llm_router = LLMRouter()
        self.LLM_LIMIT = 3  # Max LLM calls per run

    async def route_step(self, state: NeuralState) -> str:
        """
        Decides the next agent based on the current plan step.
        """
        plan = state.get_artifact("execution_plan", [])
        index = state.get_artifact("current_step_index", 0)

        # 1. Index Guard (Global)
        if index >= len(plan):
            logger.info("✅ Plan completed. Ending workflow.")
            return "end"

        current_task = plan[index]
        logger.info(f"🚦 Routing Step {index + 1}/{len(plan)}: '{current_task}'")

        # 2. Fast Path: Keyword Matching
        task_lower = current_task.lower()
        if any(x in task_lower for x in ["research", "find", "search", "investigate"]):
            return "research"
        if any(x in task_lower for x in ["architect", "design", "structure", "diagram"]):
            return "architect"
        if any(x in task_lower for x in ["code", "write", "script", "implement", "fix"]):
            return "developer"
        if any(x in task_lower for x in ["test", "validate", "check", "verify"]):
            return "tester"

        # 3. Slow Path: LLM Routing (With Rate Limiting)
        llm_count = state.get_artifact("router_llm_count", 0)

        if llm_count >= self.LLM_LIMIT:
            logger.warning(f"⚠️ Router LLM limit exceeded ({llm_count}). Fallback to 'developer'.")
            return "developer"

        logger.info("🤖 Keyword match failed. Asking LLM router...")

        try:
            prompt = [
                {"role": "system",
                 "content": "You are a Workflow Router. Map the task to an agent: [research, architect, developer, tester]. Output ONLY the agent name."},
                {"role": "user", "content": f"TASK: {current_task}"}
            ]
            response = await self.llm_router.route(state, prompt)
            agent_name = response.content.lower().strip()

            # Update Counter
            state.add_artifact("router_llm_count", llm_count + 1)

            # Mapping
            if "research" in agent_name: return "research"
            if "architect" in agent_name: return "architect"
            if "develop" in agent_name: return "developer"
            if "test" in agent_name: return "tester"

        except Exception as e:
            logger.error(f"Router LLM failed: {e}")

        # Default fallback
        return "developer"