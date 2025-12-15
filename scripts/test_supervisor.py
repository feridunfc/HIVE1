import asyncio
import os
import sys

sys.path.append(os.getcwd())

from core.graph_engine.state import NeuralState
from agents.cognitive.supervisor_agent import SupervisorAgent


# --- MOCK ROUTER (CI/CD Safe) ---
class MockLLMRouter:
    async def route(self, state, prompt):
        # LLM'i taklit eden yapı
        class MockResponse:
            content = '["Check environment variables", "Research API documentation", "Write Python script", "Validate execution"]'

        return MockResponse()


async def test_brain_surgery():
    print("🧠 Supervisor Agent Enterprise Test (Mocked)...")

    goal = "Create a CLI tool to fetch stock prices."
    state = NeuralState(goal=goal)
    supervisor = SupervisorAgent()

    # 🔥 MOCK ENJEKSİYONU
    # Gerçek API yerine sahte Router takıyoruz
    supervisor.router = MockLLMRouter()
    print("ℹ️ Mock Router enjekte edildi (API maliyeti: $0)")

    # TEST 1: İlk Planlama
    print("\n--- TEST 1: Initial Planning ---")
    state = await supervisor.execute(state)
    plan_v1 = state.get_artifact("execution_plan")
    meta_v1 = state.get_artifact("plan_metadata")

    print(f"✅ Plan v1 Created: {len(plan_v1)} steps.")
    print(f"📊 Metadata Source: {meta_v1.get('source')}")

    # TEST 2: Re-Plan (Skip Check)
    print("\n--- TEST 2: Re-Run (Should Skip) ---")
    # Logları kontrol etmek zor ama state değişmemeli
    state = await supervisor.execute(state)

    # TEST 3: Fail-Safe Simulation (Manuel Tetikleme)
    print("\n--- TEST 3: Fail-Safe Simulation ---")

    # Router'ı bozalım ki exception fırlatsın
    class BrokenRouter:
        async def route(self, s, p): raise ValueError("LLM Exploded")

    supervisor.router = BrokenRouter()

    # Yeni state ile dene (eski planı temizle)
    fail_state = NeuralState(goal="Crash Test")
    fail_state = await supervisor.execute(fail_state)

    fail_meta = fail_state.get_artifact("plan_metadata")
    print(f"🚨 Fail-Safe Source: {fail_meta.get('source')}")

    if fail_meta.get('source') == "FAILSAFE":
        print("✅ SUCCESS: Fail-safe triggered correctly.")
    else:
        print("❌ FAILURE: Fail-safe did not activate.")


if __name__ == "__main__":
    asyncio.run(test_brain_surgery())


