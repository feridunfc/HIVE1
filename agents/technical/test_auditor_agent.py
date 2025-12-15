import json
import re
from typing import Dict, Any
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from core.llm.router import LLMRouter


class TestAuditorAgent(BaseAgent):
    """
    Test Auditor Agent v1.0 (Meta-QA)
    Role: Static Analysis of Test Quality.
    Responsibility: Ensures tests are meaningful, contain assertions, and cover edge cases BEFORE sandbox execution.
    """

    def __init__(self):
        config = AgentConfig(
            name="TestAuditor",
            role="QA Architect",
            goal="Critique test code quality and coverage against requirements. Prevent weak tests.",
            tools=[]
        )
        super().__init__(config)
        self.router = LLMRouter()

    async def _execute_core(self, state: NeuralState) -> NeuralState:
        self.logger.info("🧐 Auditing Test Integrity & Coverage...")

        # 1. Kod ve Hedef Verisini Al
        code_map = state.get_artifact("generated_code", {})
        if not code_map:
            self.logger.error("🛑 Audit Failed: No code found.")
            return self._reject(state, "No code generated to audit.")

        # Kod içeriğini string'e çevir (Tek dosya veya çoklu dosya)
        code_content = ""
        if isinstance(code_map, str):
            code_content = code_map
        elif isinstance(code_map, dict):
            code_content = "\n".join([f"# FILE: {k}\n{v}" for k, v in code_map.items()])

        # 2. Denetçi Prompt'u (The Interrogator)
        system_prompt = """
        You are a Senior QA Architect (The Auditor).
        Your job is to inspect the Developer's code (Implementation + Tests) BEFORE it runs.

        CRITERIA FOR APPROVAL (STRICT):
        1. Existence: Are there actual test functions or assertions? (Looking for 'assert', 'unittest', 'pytest')
        2. Relevance: Do the tests specifically verify the user's GOAL constraints?
        3. Integrity: Are there empty try-except blocks masking errors? (Anti-pattern: except: pass)
        4. Strictness: If the goal implies a constraint (e.g. "Negative balance not allowed"), the test MUST prove this fails (e.g. assertRaises).

        Anti-Pattern Detection:
        - If the test just calls the function without checking the result -> REJECT.
        - If the test catches an exception and does nothing -> REJECT.

        Output JSON:
        {
            "approved": boolean,
            "feedback": "string (Start with 'AUDIT REJECTED:' if false, be specific about what to fix)"
        }
        """

        user_prompt = f"""
        USER GOAL: {state.goal}

        GENERATED CODE CANDIDATE:
        ```python
        {code_content[:12000]} # Truncated for token limits
        ```

        Does this code GENUINELY and STRICTLY test the goal? 
        """

        prompt = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # 3. LLM Analizi
        response = await self.router.route(state, prompt)

        try:
            content = response.content
            # JSON temizleme
            match = re.search(r"\{.*\}", content, re.DOTALL)
            if not match:
                # JSON yoksa güvenli tarafı seç: Reddet
                return self._reject(state, "Auditor output parse error. Rejecting for safety.")

            result = json.loads(match.group(0))
            approved = result.get("approved", False)
            feedback = result.get("feedback", "No feedback.")

            if approved:
                self.logger.info("✅ Audit Passed: Tests integrity verified.")
                state.add_artifact("auditor_verdict", {"approved": True})
            else:
                self.logger.warning(f"🛑 Audit Rejected: {feedback}")
                return self._reject(state, feedback)

        except Exception as e:
            self.logger.error(f"Audit process failed: {e}")
            return self._reject(state, f"Auditor internal error: {str(e)}")

        return state

    def _reject(self, state, reason):
        """Red durumunda state'i işaretle"""
        state.add_artifact("auditor_verdict", {
            "approved": False,
            "feedback": reason,
            "severity": "WEAK_TEST"
        })
        # Developer'a doğrudan geri besleme
        state.add_artifact("debug_feedback", f"QA AUDIT REJECTION: {reason}. Update the tests to be stricter.")
        return state