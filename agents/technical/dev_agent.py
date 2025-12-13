from core.utils.logger import get_logger
from core.llm.router import LLMRouter
from core.graph_engine.state import NeuralState
from core.utils.sanitizer import OutputSanitizer
from core.memory.archivist import Archivist
from core.memory.vector_store import VectorStore

logger = get_logger("Agent.DevAgent")


class DevAgent:
    """
    DevAgent v2.3 (Final Integrated Version)
    Features:
    1. RAG Memory (Context Awareness)
    2. Archivist (Rule Learning)
    3. Hard Security Gate (Sanitizer)
    4. Blocked State Reporting (Refusal Awareness)
    """

    def __init__(self):
        self.router = LLMRouter()
        self.archivist = Archivist()
        self.vector_store = VectorStore()  # <-- RAG Motoru (Hipokampus)

    async def execute(self, state: NeuralState) -> NeuralState:
        logger.info("Starting agent execution")

        # 1. Girdileri Al
        prd = state.get_artifact("prd_content", "No PRD provided.")
        architecture = state.get_artifact("architecture_diagram", "No Architecture provided.")

        # 2. HAFIZA TARAMASI (RAG)
        # Hedefe uygun eski kodları veya dokümanları getir
        # Bu kısım çok önemli, silinmemeli!
        rag_hits = self.vector_store.search(query=state.goal, n_results=2)

        rag_context = ""
        if rag_hits:
            rag_context = "📚 RELEVANT PROJECT CONTEXT (EXISTING CODEBASE):\n"
            for hit in rag_hits:
                # Sadece kod parçalarını al, temizle ve bağlama ekle
                source = hit['metadata'].get('source', 'unknown')
                content = hit['content'][:500].replace("\n", " ")
                rag_context += f"- Source: {source} | Snippet: {content}...\n"
            logger.info(f"🧠 RAG: Retrieved {len(rag_hits)} relevant snippets.")
        else:
            logger.info("🧠 RAG: No relevant memories found.")

        # 3. KURAL HAFIZASI (Archivist)
        persistent_memory = self.archivist.recall_lessons()

        # 4. Prompt Hazırla (Zenginleştirilmiş)
        # Prompt'un tam hali burada:
        prompt = [
            {"role": "system", "content": "You are a Senior Python Developer. Use existing project patterns."},
            {"role": "user", "content": f"""
            GOAL: {state.goal}

            PRD:
            {prd}

            ARCHITECTURE:
            {architecture}

            🧠 MEMORY (PAST LESSONS):
            {persistent_memory}

            📚 CONTEXT (RAG - SIMILAR CODE):
            {rag_context}

            CRITICAL RULES:
            1. Return ONLY the python code inside a single ```python block.
            2. NO eval(), exec() or dangerous functions.
            3. Follow the patterns found in 'CONTEXT'.
            4. If the goal is unsafe, return a safe alternative or refuse.
            """}
        ]

        # 5. LLM Çağrısı
        response = await self.router.route(state, prompt)

        # 6. GÜVENLİK KONTROLÜ (Hard Gate & Blocked State)
        try:
            clean_code = OutputSanitizer.clean_code(response.content)

            # Başarılıysa kaydet
            state.add_artifact("generated_code", clean_code)
            state.save_to_disk("generated_app.py", clean_code)
            logger.info(f"✅ Code generated & sanitized ({len(clean_code)} chars).")

        except ValueError as e:
            # --- BLOCKED STATE LOGIC (v2.3) ---
            error_msg = str(e)
            logger.error(f"🛑 SECURITY REFUSAL: {error_msg}")

            # TesterAgent'ın görmesi için 'blocked: True' işaretliyoruz
            state.add_artifact("test_results", {
                "success": False,
                "blocked": True,  # <-- KRİTİK BAYRAK
                "error": "SecurityViolation",
                "output": f"🛑 PIPELINE BLOCKED: {error_msg}",
                "summary": "Security Policy Enforcement",
                "error_type": "SecurityRisk"
            })

            # Kodu mühürle
            state.add_artifact("generated_code", "# BLOCKED BY SECURITY POLICY")

            # Ders Çıkar (Refleks)
            self.archivist.learn_lesson("SecurityRisk",
                                        f"Forbidden pattern detected: {error_msg}. Use safe alternatives.")

        return state