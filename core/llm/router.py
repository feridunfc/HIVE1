import time
import httpx
import json
from typing import List, Dict, Any
from core.config import settings
from core.utils.logger import get_logger
from core.llm.models import LLMResponse
from core.graph_engine.state import NeuralState

logger = get_logger("LLMRouter")


class LLMRouter:
    """
    Enterprise LLM Router with Circuit Breaker, Fast Fallback & Trace Logging.
    Supports: Google Gemini, OpenAI, Ollama.
    """

    def __init__(self):
        # Basit Circuit Breaker durumu
        self.cloud_failures = 0
        self.circuit_open_until = 0
        self.CIRCUIT_TIMEOUT = 60  # 60 saniye boyunca bulutu iptal et

    async def route(self, state: NeuralState, messages: List[Dict] = None) -> LLMResponse:
        start_time = time.time()
        msgs = messages or state.messages

        # --- SPRINT 6.5: Trace Logger Helper ---
        def _log(provider, model, status, error=None):
            latency = time.time() - start_time
            # State içinde RunManager var mı kontrol et
            if hasattr(state, "_run_manager") and state._run_manager:
                state._run_manager.log_router(provider, model, status, latency, error)

        # 1. PII Check (Güvenlik)
        if "@" in str(msgs):  # Basit regex
            _log("ollama", settings.DEFAULT_LOCAL_MODEL, "PII_DETECTED_LOCAL_FORCE")
            logger.warning("🔒 PII Detected. Forcing LOCAL execution.")
            return await self._call_ollama(msgs)

        # 2. Circuit Breaker Kontrolü
        if time.time() < self.circuit_open_until:
            _log("ollama", settings.DEFAULT_LOCAL_MODEL, "CIRCUIT_BREAKER_OPEN")
            logger.warning("⚡ Circuit Breaker OPEN. Skipping Cloud, using Local.")
            return await self._call_ollama(msgs)

        # 3. Bulut Denemesi
        try:
            if settings.GEMINI_API_KEY:
                logger.info(f"💎 Routing to GEMINI ({settings.DEFAULT_CLOUD_MODEL})...")
                response = await self._call_gemini(msgs)

                # Başarılı Bulut Çağrısı
                self.cloud_failures = 0
                _log("google", settings.DEFAULT_CLOUD_MODEL, "SUCCESS")
                return response

            elif settings.OPENAI_API_KEY:
                logger.info(f"☁️ Routing to OPENAI ({settings.DEFAULT_CLOUD_MODEL})...")
                response = await self._call_openai(msgs)

                # Başarılı Bulut Çağrısı
                self.cloud_failures = 0
                _log("openai", settings.DEFAULT_CLOUD_MODEL, "SUCCESS")
                return response

        except Exception as e:
            # Hata Loglama
            _log("google", settings.DEFAULT_CLOUD_MODEL, "FAILED", str(e))

            # Hata durumunda Circuit Breaker'ı tetikle
            self.cloud_failures += 1
            if self.cloud_failures >= 3:
                self.circuit_open_until = time.time() + self.CIRCUIT_TIMEOUT
                logger.error("⚡ Too many failures. Opening Circuit Breaker.")
                _log("system", "circuit_breaker", "OPENED")

            logger.error(f"❌ Cloud Model Failed: {e}. Fallback to LOCAL.")

            # FAST FALLBACK
            _log("ollama", settings.DEFAULT_LOCAL_MODEL, "FALLBACK_TRIGGERED")
            return await self._call_ollama(msgs)

        # Eğer hiçbir API key yoksa direkt local
        _log("ollama", settings.DEFAULT_LOCAL_MODEL, "NO_CLOUD_KEYS")
        return await self._call_ollama(msgs)

    async def _call_gemini(self, messages: List[Dict]) -> LLMResponse:
        # Google Native API (httpx ile hızlı ve hafif)
        async with httpx.AsyncClient(timeout=30.0) as client:
            contents = []
            for m in messages:
                role = "model" if m["role"] == "assistant" else "user"
                contents.append({"role": role, "parts": [{"text": m["content"]}]})

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.DEFAULT_CLOUD_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"

            resp = await client.post(url, json={
                "contents": contents,
                "generationConfig": {"temperature": 0.7}
            })

            # Hata varsa exception fırlat (Router yakalasın)
            if resp.status_code != 200:
                raise Exception(f"Gemini Error {resp.status_code}: {resp.text}")

            data = resp.json()
            try:
                content = data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                # Güvenlik önlemi: Boş veya hatalı JSON dönerse
                raise Exception(f"Invalid Gemini Response: {data}")

            return LLMResponse(
                content=content,
                model=settings.DEFAULT_CLOUD_MODEL,
                provider="google"
            )

    async def _call_openai(self, messages: List[Dict]) -> LLMResponse:
        # OpenAI Çağrısı (Stub)
        raise Exception("OpenAI not configured properly yet.")

    async def _call_ollama(self, messages: List[Dict]) -> LLMResponse:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{settings.OLLAMA_BASE_URL}/chat", json={
                "model": settings.DEFAULT_LOCAL_MODEL,
                "messages": messages,
                "stream": False
            })
            if resp.status_code == 200:
                return LLMResponse(
                    content=resp.json()["message"]["content"],
                    model=settings.DEFAULT_LOCAL_MODEL,
                    provider="ollama"
                )
            raise Exception(f"Ollama Error: {resp.status_code}")