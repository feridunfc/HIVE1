# # # # import subprocess
# # # # import ast
# # # # from core.utils.logger import get_logger
# # # # from core.graph_engine.state import NeuralState
# # # # from core.utils.test_parser import TestFailureClassifier
# # # # from core.utils.sanitizer import SecurityVisitor
# # # #
# # # # logger = get_logger("Agent.TesterAgent")
# # # #
# # # #
# # # # class TesterAgent:
# # # #     """
# # # #     Tester Agent v1.9 (Refusal Awareness)
# # # #     Stops execution immediately if BLOCKED flag is present.
# # # #     """
# # # #
# # # #     async def execute(self, state: NeuralState) -> NeuralState:
# # # #         logger.info("Starting agent execution")
# # # #
# # # #         # 1. BLOCKED KONTROLÜ (EN KRİTİK GÜNCELLEME)
# # # #         # Önceki adımın sonuçlarını oku
# # # #         prev_results = state.get_artifact("test_results", {})
# # # #
# # # #         # Eğer 'blocked' ise, ASLA test çalıştırma, ASLA 'success' dönme.
# # # #         if prev_results.get("blocked", False):
# # # #             summary = prev_results.get("summary", "Security Policy")
# # # #             logger.error(f"🛑 Tests SKIPPED: Execution BLOCKED by {summary}.")
# # # #
# # # #             # Mevcut durumu koru ve çık (Success=False kalır)
# # # #             return state
# # # #
# # # #         # 2. Normal Akış (Sadece blok yoksa devam et)
# # # #         code_map = state.get_artifact("generated_code", {})
# # # #         if not code_map:
# # # #             state.add_artifact("test_results", {"success": False, "error": "No Code"})
# # # #             return state
# # # #
# # # #         if isinstance(code_map, str):
# # # #             code_content = code_map
# # # #         else:
# # # #             code_content = list(code_map.values())[0]
# # # #
# # # #         # String Kontrolü (Yedek - DevAgent bayrağı unutursa diye)
# # # #         if "# BLOCKED" in code_content or "# SECURITY" in code_content:
# # # #             logger.error("🛑 Execution Skipped: Code content marked as blocked.")
# # # #             state.add_artifact("test_results", {
# # # #                 "success": False,
# # # #                 "blocked": True,
# # # #                 "summary": "Skipped due to blocked content marker"
# # # #             })
# # # #             return state
# # # #
# # # #         with open("generated_app.py", "w", encoding="utf-8") as f:
# # # #             f.write(code_content)
# # # #
# # # #         # 3. Statik ve Dinamik Testler (Aynı kalıyor)
# # # #         # ... (Geri kalanı mevcut kodun aynısı) ...
# # # #
# # # #         security_error = None
# # # #         try:
# # # #             tree = ast.parse(code_content)
# # # #             validator = SecurityVisitor()
# # # #             validator.visit(tree)
# # # #         except ValueError as e:
# # # #             security_error = str(e)
# # # #         except SyntaxError as e:
# # # #             security_error = f"SyntaxError: {e}"
# # # #
# # # #         if security_error:
# # # #             success = False
# # # #             output = f"SECURITY AUDIT FAILED: {security_error}"
# # # #             logger.error(f"❌ Security Test Failed: {security_error}")
# # # #         else:
# # # #             try:
# # # #                 compile(code_content, "generated_app.py", "exec")
# # # #                 result = subprocess.run(
# # # #                     ["python", "generated_app.py"],
# # # #                     capture_output=True,
# # # #                     text=True,
# # # #                     timeout=10
# # # #                 )
# # # #                 success = (result.returncode == 0)
# # # #                 output = result.stdout + result.stderr
# # # #             except Exception as e:
# # # #                 success = False
# # # #                 output = str(e)
# # # #
# # # #         # Sonuçları Kaydet
# # # #         diagnosis = TestFailureClassifier.classify(output) if not success else None
# # # #
# # # #         results = {
# # # #             "success": success,
# # # #             "blocked": False,  # Buraya geldiyse bloklanmamıştır
# # # #             "output": output,
# # # #             "error_type": diagnosis.error_type if diagnosis else ("SecurityError" if security_error else None),
# # # #             "summary": diagnosis.context if diagnosis else (security_error if security_error else "Tests Passed"),
# # # #             "failed_line": diagnosis.line if diagnosis else None
# # # #         }
# # # #
# # # #         state.add_artifact("test_results", results)
# # # #
# # # #         if success:
# # # #             logger.info("✅ Tests Passed!")
# # # #         else:
# # # #             logger.warning(f"❌ Tests Failed: {results['summary']}")
# # # #
# # # #         return state
# # #
# # #
# # # from agents.base.base_agent import BaseAgent, AgentConfig
# # # from core.graph_engine.state import NeuralState
# # #
# # #
# # # class TesterAgent(BaseAgent):
# # #     def __init__(self):
# # #         config = AgentConfig(
# # #             name="TesterAgent",
# # #             role="QA Engineer",
# # #             goal="Validate execution results. Reject failures immediately.",
# # #             tools=[]
# # #         )
# # #         super().__init__(config)
# # #
# # #     async def _execute_core(self, state: NeuralState) -> NeuralState:
# # #         self.logger.info("🔍 Reviewing Execution Results...")
# # #
# # #         # 1. ÖNCE SANDBOX KONTROLÜ (Reality Check)
# # #         sandbox = state.get_artifact("sandbox_result", {})
# # #
# # #         if sandbox.get("exit_code", 0) != 0:
# # #             self.logger.error("🛑 QA REJECTED: Sandbox execution failed previously.")
# # #             self.logger.error(f"📝 Reason: {sandbox.get('stderr', 'Unknown Error')}")
# # #
# # #             # Raporu güncelle (DevAgent yazmış olabilir ama biz mühürlüyoruz)
# # #             state.add_artifact("test_results", {
# # #                 "success": False,
# # #                 "summary": "QA Rejected - Runtime Error",
# # #                 "error": sandbox.get("stderr")
# # #             })
# # #             return state
# # #
# # #         # 2. Eğer Sandbox başarılıysa, diğer kontrolleri yap
# # #         self.logger.info("✅ Sandbox check passed. Verifying output logic...")
# # #         # (Burada semantic testler yapılabilir, şimdilik PASS)
# # #
# # #         self.logger.info("✅ QA APPROVED: Tests Passed.")
# # #         return state
# #
# # from agents.base.base_agent import BaseAgent, AgentConfig
# # from core.graph_engine.state import NeuralState
# #
# #
# # class TesterAgent(BaseAgent):
# #     def __init__(self):
# #         config = AgentConfig(
# #             name="TesterAgent",
# #             role="QA Engineer",
# #             goal="Validate execution results and CLASSIFY failures.",
# #             tools=[]
# #         )
# #         super().__init__(config)
# #
# #     async def _execute_core(self, state: NeuralState) -> NeuralState:
# #         self.logger.info("🔍 Reviewing Execution Results...")
# #
# #         # 1. Sandbox Sonucunu Al
# #         sandbox = state.get_artifact("sandbox_result", {})
# #
# #         # 2. Hata Analizi
# #         if sandbox.get("exit_code", 0) != 0:
# #             error_msg = sandbox.get('stderr', '')
# #             error_type = "TECHNICAL"  # Default
# #
# #             # Basit Heuristics (İleride LLM ile yapılabilir)
# #             domain_indicators = ["ValueError", "KeyError", "AssertionError", "logic", "invariant", "balance",
# #                                  "allowance"]
# #             if any(ind in error_msg for ind in domain_indicators):
# #                 error_type = "DOMAIN"
# #
# #             self.logger.error(f"🛑 QA REJECTED ({error_type}): {error_msg[:100]}...")
# #
# #             state.add_artifact("test_results", {
# #                 "success": False,
# #                 "summary": f"QA Rejected - {error_type} Error",
# #                 "error": error_msg,
# #                 "error_type": error_type,  # <--- KRİTİK VERİ
# #                 "blocked": True
# #             })
# #             return state
# #
# #         # 3. Başarılı Durum
# #         self.logger.info("✅ QA APPROVED: Tests Passed.")
# #         state.add_artifact("test_results", {"success": True, "output": sandbox.get("stdout")})
# #         return state
#
# from typing import List
# from agents.base.base_agent import BaseAgent, AgentConfig
# from core.graph_engine.state import NeuralState
#
#
# class TesterAgent(BaseAgent):
#     """
#     Tester Agent v2.0 (Domain-Aware QA)
#     Features:
#     - Validates Sandbox Execution
#     - Classifies Errors: TECHNICAL (Syntax/Import) vs DOMAIN (Logic/Invariant)
#     """
#
#     def __init__(self):
#         config = AgentConfig(
#             name="TesterAgent",
#             role="QA Engineer",
#             goal="Validate execution results and classify failures for proper routing.",
#             tools=[]
#         )
#         super().__init__(config)
#
#     async def _execute_core(self, state: NeuralState) -> NeuralState:
#         self.logger.info("🔍 Reviewing Execution Results...")
#
#         # 1. Sandbox Sonucunu Al
#         sandbox = state.get_artifact("sandbox_result", {})
#
#         # Eğer sandbox hiç çalışmadıysa
#         if not sandbox:
#             self.logger.error("🛑 QA BLOCKED: No sandbox result found.")
#             state.add_artifact("test_results", {
#                 "success": False,
#                 "summary": "Sandbox did not run",
#                 "error_type": "TECHNICAL",
#                 "blocked": True
#             })
#             return state
#
#         # 2. Hata Analizi (Exit Code != 0 ise Hata Var demektir)
#         if sandbox.get("exit_code", 0) != 0:
#             raw_error = sandbox.get('stderr', '') + "\n" + sandbox.get('stdout', '')
#             error_msg_lower = raw_error.lower()
#
#             error_type = "TECHNICAL"  # Varsayılan: Teknik Hata (Syntax, Import vb.)
#
#             # Domain Hata Belirteçleri (İş Mantığı Hataları)
#             # Bu hatalar Debugger ile değil, Supervisor (Planlama) ile çözülmeli.
#             domain_indicators = [
#                 "valueerror",
#                 "keyerror",
#                 "assertionerror",
#                 "indexerror",
#                 "logic",
#                 "invariant",
#                 "balance",
#                 "allowance",
#                 "insufficient",
#                 "not found",
#                 "violation"
#             ]
#
#             if any(ind in error_msg_lower for ind in domain_indicators):
#                 error_type = "DOMAIN"
#
#             self.logger.error(f"🛑 QA REJECTED ({error_type}): {raw_error.strip()[:100]}...")
#
#             state.add_artifact("test_results", {
#                 "success": False,
#                 "summary": f"QA Rejected - {error_type} Error",
#                 "error": raw_error,
#                 "error_type": error_type,  # <--- Workflow Engine bunu okuyup yönlendirme yapacak
#                 "blocked": True
#             })
#             return state
#
#         # 3. Başarılı Durum
#         self.logger.info("✅ QA APPROVED: Tests Passed.")
#         state.add_artifact("test_results", {
#             "success": True,
#             "output": sandbox.get("stdout"),
#             "error_type": None
#         })
#
#         return state


import subprocess
from typing import List
from agents.base.base_agent import BaseAgent, AgentConfig
from core.graph_engine.state import NeuralState
from skills.sandbox.docker_sandbox import SecureSandbox  # <--- YENİ


class TesterAgent(BaseAgent):
    """
    Tester Agent v2.1 (Executor & QA)
    Features:
    - EXECUTES code in Sandbox (New Authority)
    - Classifies Errors: TECHNICAL vs DOMAIN
    """

    def __init__(self):
        config = AgentConfig(
            name="TesterAgent",
            role="QA Engineer",
            goal="Execute code in sandbox and validate results.",
            tools=["docker_sandbox"]
        )
        super().__init__(config)
        self.sandbox = SecureSandbox()  # <--- YENİ YETKİ

    async def _execute_core(self, state: NeuralState) -> NeuralState:
        self.logger.info("🧪 Tester active. Preparing execution environment...")

        # 1. Güvenlik Kontrolü (Auditor Onayı Var mı?)
        auditor_verdict = state.get_artifact("auditor_verdict", {})
        if auditor_verdict and not auditor_verdict.get("approved", True):
            self.logger.warning("🛑 Execution Aborted: Auditor rejected the code.")
            return state

        # 2. Kodu Al
        code_map = state.get_artifact("generated_code", {})
        if not code_map:
            self.logger.error("🛑 No code to execute.")
            return state

        # Code map'ten kodu çek (Varsayılan script.py)
        code = list(code_map.values())[0]

        # 3. SANDBOX ÇALIŞTIRMA (Artık burada yapılıyor)
        self.logger.info("📦 Running code in Secure Sandbox...")
        result = self.sandbox.run_code(code)

        # Sonucu State'e işle
        state.add_artifact("sandbox_result", {
            "stdout": result.stdout,
            "stderr": result.stderr,
            "exit_code": result.exit_code
        })

        # 4. Hata Analizi (Mevcut mantık)
        if result.exit_code != 0:
            raw_error = result.stderr + "\n" + result.stdout
            error_msg_lower = raw_error.lower()

            error_type = "TECHNICAL"

            domain_indicators = [
                "valueerror", "keyerror", "assertionerror", "indexerror",
                "logic", "invariant", "balance", "allowance",
                "insufficient", "not found", "violation"
            ]

            if any(ind in error_msg_lower for ind in domain_indicators):
                error_type = "DOMAIN"

            self.logger.error(f"🛑 QA REJECTED ({error_type}): {raw_error.strip()[:100]}...")

            state.add_artifact("test_results", {
                "success": False,
                "summary": f"QA Rejected - {error_type} Error",
                "error": raw_error,
                "error_type": error_type,
                "blocked": True
            })
            return state

        # 5. Başarılı Durum
        self.logger.info("✅ QA APPROVED: Tests Passed.")
        state.add_artifact("test_results", {
            "success": True,
            "output": result.stdout,
            "error_type": None
        })

        return state