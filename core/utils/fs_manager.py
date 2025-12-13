import os
import json
import uuid
from datetime import datetime
from pathlib import Path


class RunManager:
    """
    Sprint 6.5.2: Merkezi Dosya, Run ve Metrik Yöneticisi.
    """

    def __init__(self, goal_preview: str):
        # Klasör İsmi: YYYY-MM-DD_HH-MM_UUID
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        short_id = str(uuid.uuid4())[:8]
        clean_goal = "".join([c if c.isalnum() else "_" for c in goal_preview])[:20]

        self.run_id = f"{timestamp}_{short_id}_{clean_goal}"
        self.base_dir = Path("runs") / self.run_id
        self.artifacts_dir = self.base_dir / "artifacts"

        # Klasörleri oluştur
        os.makedirs(self.artifacts_dir, exist_ok=True)

        # Log dosyaları
        self.router_log_path = self.base_dir / "trace_router.log"
        self.agent_trace_path = self.base_dir / "trace_agents.jsonl"

    def log_router(self, provider: str, model: str, status: str, latency: float, error: str = None):
        """Router kararlarını loglar."""
        log_entry = f"[{datetime.now().time()}] PROVIDER={provider} | MODEL={model} | STATUS={status} | LATENCY={latency:.2f}s"
        if error:
            log_entry += f" | ERROR={error}"

        with open(self.router_log_path, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")

    def log_agent_trace(self, agent_name: str, input_data: str, output_data: str, duration: float):
        """Agent'ın ne düşündüğünü ve ne ürettiğini kaydeder."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "agent": agent_name,
            "duration": duration,
            "input_snippet": str(input_data)[:200],
            "output": str(output_data)
        }
        with open(self.agent_trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def save_artifact(self, filename: str, content: str):
        """Sonuç dosyasını kaydeder."""
        path = self.artifacts_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return str(path)

    # --- SPRINT 6.5.1 EKLENTİSİ ---
    def save_metrics(self, metrics: dict):
        """Sistemin performans karnesini çıkarır."""
        metrics_path = self.base_dir / "system_metrics.json"
        with open(metrics_path, "w", encoding="utf-8") as f:
            json.dump(metrics, f, indent=4, ensure_ascii=False)
        return str(metrics_path)