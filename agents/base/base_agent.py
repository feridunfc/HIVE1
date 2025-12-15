from abc import ABC, abstractmethod
from typing import List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
from enum import Enum

from core.utils.logger import get_logger
from core.graph_engine.state import NeuralState
from core.monitoring.metrics import AgentMetrics


class AgentStatus(Enum):
    IDLE = "idle"
    PROCESSING = "processing"
    ERROR = "error"
    CIRCUIT_OPEN = "circuit_open"


@dataclass
class AgentConfig:
    name: str
    role: str
    goal: str
    tools: List[str] = field(default_factory=list)
    max_retries: int = 3
    timeout_seconds: int = 60


class CircuitBreaker:
    """Prevents cascading failures."""

    def __init__(self, threshold=3, recovery_timeout=60):
        self.failures = 0
        self.threshold = threshold
        self.recovery_timeout = recovery_timeout
        self.last_failure_time = None
        self.is_open = False

    def check(self) -> bool:
        if not self.is_open: return True
        if (datetime.now() - self.last_failure_time).total_seconds() > self.recovery_timeout:
            self.is_open = False
            self.failures = 0
            return True
        return False

    def record_failure(self):
        self.failures += 1
        if self.failures >= self.threshold:
            self.is_open = True
            self.last_failure_time = datetime.now()

    def record_success(self):
        self.failures = 0
        self.is_open = False


class BaseAgent(ABC):
    """
    Enterprise Base Agent v2.0
    """

    def __init__(self, config: AgentConfig):
        self.config = config
        self.logger = get_logger(f"Agent.{config.name}")
        self.status = AgentStatus.IDLE
        self.metrics = AgentMetrics()
        self.circuit_breaker = CircuitBreaker()
        self._state_lock = asyncio.Lock()

    async def execute(self, state: NeuralState) -> NeuralState:
        async with self._state_lock:
            if not self.circuit_breaker.check():
                self.logger.error("🛑 Circuit Breaker OPEN. Skipping execution.")
                state.add_artifact("error", "Service Unavailable (Circuit Open)")
                return state

            self.status = AgentStatus.PROCESSING
            start_time = datetime.now()

            try:
                result_state = await self._execute_with_retry(state)

                duration = (datetime.now() - start_time).total_seconds()
                self.metrics.record(success=True, latency=duration)
                self.circuit_breaker.record_success()
                self.status = AgentStatus.IDLE
                return result_state

            except Exception as e:
                duration = (datetime.now() - start_time).total_seconds()
                self.metrics.record(success=False, latency=duration, error=str(e))
                self.circuit_breaker.record_failure()
                self.status = AgentStatus.ERROR

                self.logger.error(f"❌ Critical Agent Failure: {e}")
                state.add_artifact("error", str(e))
                return state

    async def _execute_with_retry(self, state: NeuralState) -> NeuralState:
        last_error = None
        for attempt in range(self.config.max_retries):
            try:
                return await self._execute_core(state)
            except Exception as e:
                last_error = e
                self.metrics.increment_retry()
                self.logger.warning(f"⚠️ Attempt {attempt + 1} failed: {e}. Retrying...")
                await asyncio.sleep(2 ** attempt)

        raise last_error

    @abstractmethod
    async def _execute_core(self, state: NeuralState) -> NeuralState:
        pass