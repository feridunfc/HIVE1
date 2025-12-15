# import json
# import re
# import uuid  # <--- YENİ
# from typing import List, Dict, Any
# from core.utils.logger import get_logger
# from agents.base.base_agent import BaseAgent, AgentConfig
# from core.graph_engine.state import NeuralState
# from core.llm.router import LLMRouter
#
#
# class SupervisorAgent(BaseAgent):
#     """
#     Supervisor Agent v2.2 (Enterprise Locked)
#     Features: Revision Aware, Context Aware, Traceable (UUID)
#     """
#
#     def __init__(self):
#         config = AgentConfig(
#             name="Supervisor",
#             role="Project Manager",
#             goal="Decompose complex tasks into executable steps."
#         )
#         super().__init__(config)
#         self.router = LLMRouter()
#         self.retry_limit = 2
#
#
#     async def _execute_core(self, state: NeuralState) -> NeuralState:
#         self.logger.info("🧠 Supervisor active. Analyzing context...")
#
#         # --- 1. DURUM ANALİZİ (Condition Check) ---
#         existing_plan = state.get_artifact("execution_plan")
#         revision = state.get_artifact("plan_revision", 0)
#
#         # Eğer geçerli bir plan var ve revizyon istenmemişse, karışma.
#         if existing_plan and revision == 0:
#             self.logger.info("📋 Valid plan exists. Skipping decomposition.")
#             return state
#
#         if revision > 0:
#             self.logger.info(f"🔄 Plan Revision Requested (Rev: {revision}).")
#
#         # Context okuma (Hata ayıklama veya geri besleme verisi)
#         context = state.get_artifact("supervisor_context", "No explicit feedback provided.")
#
#         # --- 2. PROMPTING (Strateji Kurulumu) ---
#         system_prompt = """
#            You are a Senior Technical Project Manager.
#            Break down the user goal into atomic, sequential technical tasks.
#
#            Available Agents:
#            - Researcher: Web search, API discovery.
#            - Architect: System design, structure.
#            - Developer: Code implementation.
#            - Tester: Validation.
#
#            Output format: JSON List of Strings only.
#            Example: ["Task 1", "Task 2"]
#            """
#
#         user_prompt = f"GOAL: {state.goal}\nCONTEXT: {context}"
#
#         prompt = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt}
#         ]
#
#         # LLM Çağrısı
#         response = await self.router.route(state, prompt)
#
#         # --- 3. PARSING & STATE UPDATE (Uygulama) ---
#         try:
#             content = response.content
#             # Regex: Köşeli parantez içini yakala (Satır sonlarından bağımsız)
#             match = re.search(r"\[(.*?)\]", content, re.DOTALL)
#
#             if not match:
#                 raise ValueError("No JSON list found in response")
#
#             # String'i JSON listesine çevir
#             plan_str = f"[{match.group(1)}]"
#             plan = json.loads(plan_str)
#
#             if not isinstance(plan, list):
#                 raise ValueError("Parsed output is not a list")
#
#             # Loglama
#             self.logger.info(f"📋 Strategic Plan Created ({len(plan)} steps):")
#             for i, step in enumerate(plan):
#                 self.logger.info(f"  {i + 1}. {step}")
#
#             # --- KRİTİK STATE GÜNCELLEMELERİ ---
#             state.add_artifact("execution_plan", plan)
#             state.add_artifact("current_step_index", 0)
#
#             # 🔥 ÖNEMLİ: Yeni plan yapıldığı için Router'ın LLM limitini sıfırla
#             state.add_artifact("router_llm_count", 0)
#
#             # Traceability & Observability
#             state.add_artifact("plan_metadata", {
#                 "plan_id": str(uuid.uuid4()),
#                 "created_by": self.config.name,
#                 "revision": revision,
#                 "context_used": bool(context != "No explicit feedback provided."),
#                 "step_count": len(plan),
#                 "source": "LLM-Router"
#             })
#
#             # Temizlik
#             state.add_artifact("plan_revision", 0)
#             state.add_artifact("supervisor_context", "")
#
#         except Exception as e:
#             self.logger.error(f"❌ Plan parsing failed: {e}")
#
#             # --- FAIL-SAFE (Acil Durum Modu) ---
#             # Parse edemezse hedefi tek adımlık görev olarak ata
#             state.add_artifact("execution_plan", [state.goal])
#             state.add_artifact("current_step_index", 0)
#             state.add_artifact("router_llm_count", 0)  # Fail-safe modunda da sıfırla
#
#             state.add_artifact("plan_metadata", {
#                 "plan_id": str(uuid.uuid4()),
#                 "created_by": self.config.name,
#                 "revision": revision,
#                 "context_used": False,
#                 "step_count": 1,
#                 "source": "FAILSAFE",
#                 "error_reason": str(e)
#             })
#
#         return state
#
#
# # ... (Importlar aynı)
# from core.memory.archivist import Archivist
#
#
# class SupervisorAgent(BaseAgent):
#     def __init__(self):
#         config = AgentConfig(
#             name="Supervisor",
#             role="Project Manager",
#             goal="Decompose complex tasks into executable steps."
#         )
#         super().__init__(config)
#         self.router = LLMRouter()
#         self.retry_limit = 2
#         self.archivist = Archivist()
#
#     async def _execute_core(self, state: NeuralState) -> NeuralState:
#         self.logger.info("🧠 Supervisor active. Analyzing context...")
#
#         # --- 1. DURUM ANALİZİ ---
#         existing_plan = state.get_artifact("execution_plan")
#         revision = state.get_artifact("plan_revision", 0)
#
#         if existing_plan and revision == 0:
#             self.logger.info("📋 Valid plan exists. Skipping decomposition.")
#             return state
#
#         # --- HAFIZA ÇAĞRISI (Memory Recall) ---
#         # Memory is ONLY used for first-time planning, never during fixes.
#         memory_context = ""
#         if revision == 0:
#             past_plan = self.archivist.retrieve_relevant_plan(state.goal)
#             if past_plan:
#                 memory_context = f"""
#                 💡 RECALLED MEMORY: You have solved a similar task before.
#                 Proven plan structure:
#                 {json.dumps(past_plan)}
#
#                 ⚠️ IMPORTANT:
#                 - This plan is a reference only.
#                 - The recalled plan may contain outdated or context-specific assumptions.
#                 - DO NOT blindly reuse it.
#                 - Critically adapt it to the current context and goal.
#                 """
#                 self.logger.info("🧠 Subconscious memory activated for planning.")
#
#         if revision > 0:
#             self.logger.info(f"🔄 Plan Revision Requested (Rev: {revision}).")
#
#         context = state.get_artifact("supervisor_context", "No explicit feedback provided.")
#
#         # --- PROMPTING ---
#         system_prompt = """
#         You are a Senior Technical Project Manager.
#         Break down the user goal into atomic, sequential technical tasks.
#
#         Available Agents:
#         - Researcher: Web search, API discovery.
#         - Architect: System design, structure.
#         - Developer: Code implementation.
#         - Tester: Validation.
#
#         Output format: JSON List of Strings only.
#         Example: ["Task 1", "Task 2"]
#         """
#
#         # Memory Context'i buraya enjekte ediyoruz (Uyarılarla birlikte)
#         user_prompt = f"GOAL: {state.goal}\nCONTEXT: {context}\n{memory_context}"
#
#         # ... (Geri kalan kodlar prompt çağırma, regex, json parse, metadata aynı) ...
#         prompt = [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": user_prompt}
#         ]
#
#         response = await self.router.route(state, prompt)
#
#         try:
#             content = response.content
#             match = re.search(r"\[(.*?)\]", content, re.DOTALL)
#
#             if not match:
#                 raise ValueError("No JSON list found in response")
#
#             plan_str = f"[{match.group(1)}]"
#             plan = json.loads(plan_str)
#
#             if not isinstance(plan, list):
#                 raise ValueError("Parsed output is not a list")
#
#             self.logger.info(f"📋 Strategic Plan Created ({len(plan)} steps):")
#             for i, step in enumerate(plan):
#                 self.logger.info(f"  {i + 1}. {step}")
#
#             state.add_artifact("execution_plan", plan)
#             state.add_artifact("current_step_index", 0)
#
#             # Router Kotasını Sıfırla
#             state.add_artifact("router_llm_count", 0)
#
#             # Metadata
#             state.add_artifact("plan_metadata", {
#                 "plan_id": str(uuid.uuid4()),
#                 "created_by": self.config.name,
#                 "revision": revision,
#                 "context_used": bool(context != "No explicit feedback provided."),
#                 "memory_used": bool(memory_context),  # Hafıza kullanıldı mı?
#                 "step_count": len(plan),
#                 "source": "LLM-Router"
#             })
#
#             state.add_artifact("plan_revision", 0)
#             state.add_artifact("supervisor_context", "")
#
#         except Exception as e:
#             # ... (Fail safe kodları aynı) ...
#             self.logger.error(f"❌ Plan parsing failed: {e}")
#             state.add_artifact("execution_plan", [state.goal])
#             state.add_artifact("current_step_index", 0)
#             state.add_artifact("router_llm_count", 0)
#
#             state.add_artifact("plan_metadata", {
#                 "plan_id": str(uuid.uuid4()),
#                 "created_by": self.config.name,
#                 "revision": revision,
#                 "context_used": False,
#                 "step_count": 1,
#                 "source": "FAILSAFE",
#                 "error_reason": str(e)
#             })
#
#         return state


import json
import re
import uuid
from typing import List, Dict, Any
from core.utils.logger import get_logger
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from core.llm.router import LLMRouter
from core.memory.archivist import Archivist


class SupervisorAgent(BaseAgent):
    """
    Supervisor Agent v2.5 (Platform Edition)
    Features:
    - Revision Aware (Re-planning capabilities)
    - Context Aware (Feedback loops)
    - Traceable (UUIDs for plans)
    - Memory Augmented (Uses Archivist for past strategies)
    """

    def __init__(self):
        config = AgentConfig(
            name="Supervisor",
            role="Project Manager",
            goal="Decompose complex tasks into executable steps."
        )
        super().__init__(config)
        self.router = LLMRouter()
        self.retry_limit = 2
        self.archivist = Archivist()  # Hafıza modülü entegrasyonu

    async def _execute_core(self, state: NeuralState) -> NeuralState:
        self.logger.info("🧠 Supervisor active. Analyzing context...")

        # --- 1. DURUM ANALİZİ (Condition Check) ---
        existing_plan = state.get_artifact("execution_plan")
        revision = state.get_artifact("plan_revision", 0)

        # Eğer geçerli bir plan var ve revizyon istenmemişse, karışma.
        if existing_plan and revision == 0:
            self.logger.info("📋 Valid plan exists. Skipping decomposition.")
            return state

        # --- HAFIZA ÇAĞRISI (Memory Recall) ---
        # Hafıza SADECE ilk planlama anında kullanılır, tamir (fix) sırasında kullanılmaz.
        memory_context = ""
        if revision == 0:
            past_plan = self.archivist.retrieve_relevant_plan(state.goal)
            if past_plan:
                memory_context = f"""
                💡 RECALLED MEMORY: You have solved a similar task before.
                Proven plan structure:
                {json.dumps(past_plan)}

                ⚠️ IMPORTANT: 
                - This plan is a reference only.
                - The recalled plan may contain outdated or context-specific assumptions.
                - DO NOT blindly reuse it. 
                - Critically adapt it to the current context and goal.
                """
                self.logger.info("🧠 Subconscious memory activated for planning.")

        if revision > 0:
            self.logger.info(f"🔄 Plan Revision Requested (Rev: {revision}).")

        # Context okuma (Hata ayıklama veya geri besleme verisi)
        context = state.get_artifact("supervisor_context", "No explicit feedback provided.")

        # --- 2. PROMPTING (Strateji Kurulumu) ---
        system_prompt = """
        You are a Senior Technical Project Manager.
        Break down the user goal into atomic, sequential technical tasks.

        Available Agents:
        - Researcher: Web search, API discovery.
        - Architect: System design, structure.
        - Developer: Code implementation.
        - Tester: Validation.

        Output format: JSON List of Strings only.
        Example: ["Task 1", "Task 2"]
        """

        # Hafıza ve Context'i enjekte et
        user_prompt = f"GOAL: {state.goal}\nCONTEXT: {context}\n{memory_context}"

        prompt = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # LLM Çağrısı
        response = await self.router.route(state, prompt)

        # --- 3. PARSING & STATE UPDATE (Uygulama) ---
        try:
            content = response.content
            # Regex: Köşeli parantez içini yakala (Satır sonlarından bağımsız)
            match = re.search(r"\[(.*?)\]", content, re.DOTALL)

            if not match:
                raise ValueError("No JSON list found in response")

            # String'i JSON listesine çevir
            plan_str = f"[{match.group(1)}]"
            plan = json.loads(plan_str)

            if not isinstance(plan, list):
                raise ValueError("Parsed output is not a list")

            # Loglama
            self.logger.info(f"📋 Strategic Plan Created ({len(plan)} steps):")
            for i, step in enumerate(plan):
                self.logger.info(f"  {i + 1}. {step}")

            # --- KRİTİK STATE GÜNCELLEMELERİ ---
            state.add_artifact("execution_plan", plan)
            state.add_artifact("current_step_index", 0)

            # 🔥 ÖNEMLİ: Yeni plan yapıldığı için Router'ın LLM limitini sıfırla
            state.add_artifact("router_llm_count", 0)

            # Traceability & Observability
            state.add_artifact("plan_metadata", {
                "plan_id": str(uuid.uuid4()),
                "created_by": self.config.name,
                "revision": revision,
                "context_used": bool(context != "No explicit feedback provided."),
                "memory_used": bool(memory_context),  # Hafıza kullanıldı mı?
                "step_count": len(plan),
                "source": "LLM-Router"
            })

            # Temizlik
            state.add_artifact("plan_revision", 0)
            state.add_artifact("supervisor_context", "")

        except Exception as e:
            self.logger.error(f"❌ Plan parsing failed: {e}")

            # --- FAIL-SAFE (Acil Durum Modu) ---
            # Parse edemezse hedefi tek adımlık görev olarak ata
            state.add_artifact("execution_plan", [state.goal])
            state.add_artifact("current_step_index", 0)
            state.add_artifact("router_llm_count", 0)  # Fail-safe modunda da sıfırla

            state.add_artifact("plan_metadata", {
                "plan_id": str(uuid.uuid4()),
                "created_by": self.config.name,
                "revision": revision,
                "context_used": False,
                "step_count": 1,
                "source": "FAILSAFE",
                "error_reason": str(e)
            })

        return state