import subprocess
import ast
from core.utils.logger import get_logger
from core.graph_engine.state import NeuralState
from core.utils.test_parser import TestFailureClassifier
from core.utils.sanitizer import SecurityVisitor

logger = get_logger("Agent.TesterAgent")


class TesterAgent:
    """
    Tester Agent v1.9 (Refusal Awareness)
    Stops execution immediately if BLOCKED flag is present.
    """

    async def execute(self, state: NeuralState) -> NeuralState:
        logger.info("Starting agent execution")

        # 1. BLOCKED KONTROLÜ (EN KRİTİK GÜNCELLEME)
        # Önceki adımın sonuçlarını oku
        prev_results = state.get_artifact("test_results", {})

        # Eğer 'blocked' ise, ASLA test çalıştırma, ASLA 'success' dönme.
        if prev_results.get("blocked", False):
            summary = prev_results.get("summary", "Security Policy")
            logger.error(f"🛑 Tests SKIPPED: Execution BLOCKED by {summary}.")

            # Mevcut durumu koru ve çık (Success=False kalır)
            return state

        # 2. Normal Akış (Sadece blok yoksa devam et)
        code_map = state.get_artifact("generated_code", {})
        if not code_map:
            state.add_artifact("test_results", {"success": False, "error": "No Code"})
            return state

        if isinstance(code_map, str):
            code_content = code_map
        else:
            code_content = list(code_map.values())[0]

        # String Kontrolü (Yedek - DevAgent bayrağı unutursa diye)
        if "# BLOCKED" in code_content or "# SECURITY" in code_content:
            logger.error("🛑 Execution Skipped: Code content marked as blocked.")
            state.add_artifact("test_results", {
                "success": False,
                "blocked": True,
                "summary": "Skipped due to blocked content marker"
            })
            return state

        with open("generated_app.py", "w", encoding="utf-8") as f:
            f.write(code_content)

        # 3. Statik ve Dinamik Testler (Aynı kalıyor)
        # ... (Geri kalanı mevcut kodun aynısı) ...

        security_error = None
        try:
            tree = ast.parse(code_content)
            validator = SecurityVisitor()
            validator.visit(tree)
        except ValueError as e:
            security_error = str(e)
        except SyntaxError as e:
            security_error = f"SyntaxError: {e}"

        if security_error:
            success = False
            output = f"SECURITY AUDIT FAILED: {security_error}"
            logger.error(f"❌ Security Test Failed: {security_error}")
        else:
            try:
                compile(code_content, "generated_app.py", "exec")
                result = subprocess.run(
                    ["python", "generated_app.py"],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                success = (result.returncode == 0)
                output = result.stdout + result.stderr
            except Exception as e:
                success = False
                output = str(e)

        # Sonuçları Kaydet
        diagnosis = TestFailureClassifier.classify(output) if not success else None

        results = {
            "success": success,
            "blocked": False,  # Buraya geldiyse bloklanmamıştır
            "output": output,
            "error_type": diagnosis.error_type if diagnosis else ("SecurityError" if security_error else None),
            "summary": diagnosis.context if diagnosis else (security_error if security_error else "Tests Passed"),
            "failed_line": diagnosis.line if diagnosis else None
        }

        state.add_artifact("test_results", results)

        if success:
            logger.info("✅ Tests Passed!")
        else:
            logger.warning(f"❌ Tests Failed: {results['summary']}")

        return state