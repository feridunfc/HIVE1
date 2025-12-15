import re
from typing import Dict, Any
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from core.llm.router import LLMRouter


# Sandbox ve Archivist importlarını kaldırdık!

class DevAgent(BaseAgent):
    """
    DevAgent v2.2 (Pure Creator)
    Role: Implements code based on plan.
    Authority: CANNOT execute code. CANNOT access memory directly.
    Responsibility: Write strict, high-quality Python code.
    """

    def __init__(self):
        config = AgentConfig(
            name="DevAgent",
            role="Senior Python Developer",
            goal="Write clean, executable Python code satisfying requirements.",
            tools=[]  # Sandbox aracı elinden alındı
        )
        super().__init__(config)
        self.router = LLMRouter()

    async def _execute_core(self, state: NeuralState) -> NeuralState:
        self.logger.info("🧪 DevAgent active. Drafting implementation...")

        # 1. Girdileri Topla
        goal = state.goal
        plan = state.get_artifact("execution_plan", [])
        tech_stack = state.get_artifact("tech_stack", "Standard Python 3.11")

        # Feedback varsa al (Auditor veya Tester'dan gelen)
        feedback = state.get_artifact("debug_feedback", None)
        feedback_prompt = f"\n⚠️ FEEDBACK FROM QA/AUDIT: {feedback}\nFIX THIS ISSUE IMMEDIATELY." if feedback else ""

        # 2. Prompt Hazırla
        system_prompt = f"""
        You are a Senior Python Developer.
        Your task: Write a COMPLETE, RUNNABLE Python script (main.py) for the user's goal.

        Tech Stack: {tech_stack}

        Requirements:
        1. Use 'if __name__ == "__main__":' block.
        2. Handle exceptions gracefully.
        3. If the goal asks for a specific class or function, implement it exactly.
        4. Include unit tests using 'unittest' or 'assert' statements within the same file if no separate test requirement exists.
        5. Output ONLY the code inside ```python ... ``` blocks.
        """

        user_prompt = f"""
        CURRENT TASK: {goal}
        FULL PLAN: {plan}
        {feedback_prompt}

        Write the code now. Do not execute it. Just write it.
        """

        prompt = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # 3. Kod Üretimi (Tek seferlik, döngü yok çünkü sandbox yok)
        try:
            response = await self.router.route(state, prompt)
            content = response.content

            # Kod Bloklarını Ayıkla
            code_match = re.search(r"```python(.*?)```", content, re.DOTALL)
            if not code_match:
                # Fallback: Belki markdown yok, direkt kod var
                if "def " in content or "import " in content:
                    code = content
                else:
                    raise ValueError("No python code block found.")
            else:
                code = code_match.group(1).strip()

            # Dosyaya Yaz (Hazırlık aşaması)
            file_path = "/app/script.py"
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(code)

            self.logger.info("💾 Code drafted and saved to /app/script.py")

            # State'e Ekle
            state.add_artifact("generated_code", {"script.py": code})

            # NOT: Sandbox çalıştırmıyoruz! Topu Auditor'a atıyoruz.

        except Exception as e:
            self.logger.error(f"DevAgent Generation Failed: {e}")
            # Hata durumunda kod boş kalır, Auditor bunu yakalayıp reddeder.

        return state