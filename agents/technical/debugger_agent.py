from core.utils.logger import get_logger
from core.llm.router import LLMRouter
from core.graph_engine.state import NeuralState
from core.memory.archivist import Archivist
from core.memory.vector_store import VectorStore  # <-- YENİ SİNAPS
from core.utils.sanitizer import OutputSanitizer
from core.utils.semantic_diff import SemanticDiff

logger = get_logger("Agent.DebuggerAgent")


class DebuggerAgent:
    """
    Debugger Agent v2.1 (Full Memory Access)
    Accesses:
    1. Short-Term Memory (State Artifacts)
    2. Rule Memory (Archivist JSON)
    3. Semantic Memory (VectorStore RAG)
    """

    def __init__(self):
        self.router = LLMRouter()
        self.archivist = Archivist()
        self.vector_store = VectorStore()  # <-- Bağlantı Kuruldu

    async def execute(self, state: NeuralState) -> NeuralState:
        logger.info("Starting agent execution")

        # 1. Girdiler (Tester'ın normalize ettiği veriyi al)
        test_results = state.get_artifact("test_results", {})
        if test_results.get("success", False):
            return state

        error_summary = test_results.get("summary", "Unknown")
        error_type = test_results.get("error_type", "GeneralError")
        raw_output = test_results.get("output", "")

        code_artifact = state.get_artifact("generated_code", "")
        old_code = code_artifact if isinstance(code_artifact, str) else str(code_artifact)

        # 2. HAFIZA SORGUSU (Dual Memory)

        # A. Kural Hafızası (Archivist)
        self.archivist.learn_lesson(error_type, f"Fix strategy for {error_summary}")
        rule_context = self.archivist.recall_lessons()

        # B. Semantik Hafıza (Vector Store - RAG)
        # Hata mesajına veya kodun kendisine benzer geçmiş çözümleri ara
        # Örn: "ImportError numpy" ile ilgili geçmiş kodları bul
        vector_hits = self.vector_store.search(query=f"{error_type} {error_summary}", n_results=2)

        rag_context = ""
        if vector_hits:
            rag_context = "📚 RELEVANT PAST CODE SNIPPETS (FROM VECTOR MEMORY):\n"
            for hit in vector_hits:
                rag_context += f"--- Source: {hit['metadata']['source']} ---\n{hit['content'][:300]}...\n"

        # 3. TEŞHİS ve DÜZELTME
        logger.info(f"🚑 Fixing {error_type} using RAG & Rules.")

        prompt = [
            {"role": "system", "content": "You are a Python Debugging Expert. Apply a surgical fix."},
            {"role": "user", "content": f"""
            GOAL: Fix the code.

            ERROR TYPE: {error_type}
            SUMMARY: {error_summary}
            FULL LOG:
            {raw_output[-500:]} 

            BROKEN CODE:
            ```python
            {old_code}
            ```

            🧠 MEMORY CONTEXT:
            {rule_context}

            {rag_context}

            INSTRUCTIONS:
            1. Return ONLY the corrected python code.
            2. Do NOT change logic unrelated to the error (Anti-Delirium).
            3. Ensure valid syntax and security.
            """}
        ]

        response = await self.router.route(state, prompt)
        new_code = OutputSanitizer.clean_code(response.content)

        # 4. RAPORLAMA (Diff)
        diff = SemanticDiff.get_diff(old_code, new_code)
        logger.info(f"🔍 Fix Applied:\n{diff}")
        state.add_artifact("last_fix_diff", diff)

        # 5. KAYIT
        state.add_artifact("generated_code", new_code)
        state.save_to_disk("generated_app.py", new_code)

        return state