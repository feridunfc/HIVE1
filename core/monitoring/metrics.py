from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class AgentMetrics:
    """
    Enterprise Metrics Collector.
    Tracks performance, reliability and health.
    """
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_latency: float = 0.0
    total_tokens: int = 0
    retry_count: int = 0
    last_error: str = None

    def record(self, success: bool, latency: float, tokens: int = 0, error: str = None):
        self.total_requests += 1
        self.total_latency += latency
        self.total_tokens += tokens

        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
            self.last_error = error

    def increment_retry(self):
        self.retry_count += 1

    def to_dict(self) -> Dict[str, Any]:
        avg_lat = self.total_latency / self.total_requests if self.total_requests > 0 else 0
        return {
            "requests": self.total_requests,
            "success_rate": f"{(self.successful_requests / self.total_requests * 100):.1f}%" if self.total_requests else "0%",
            "avg_latency": f"{avg_lat:.2f}s",
            "retries": self.retry_count,
            "health": "Healthy" if not self.last_error else "Degraded"
        }