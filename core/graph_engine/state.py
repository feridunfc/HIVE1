# core/graph_engine/state.py
from __future__ import annotations
import uuid
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field, PrivateAttr
from datetime import datetime


class NeuralState(BaseModel):
    """
    Shared state object for the Neural Graph Engine.
    Acts as the 'short-term memory' for the swarm.
    Now equipped with RunManager for disk logging (Sprint 6.5).
    """
    # Kimlik ve Hedef
    run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    goal: str
    mode: str = "default"

    # Durum Takibi
    step: int = 0
    created_at: datetime = Field(default_factory=datetime.now)

    # Hafıza ve Çıktılar
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    artifacts: Dict[str, Any] = Field(default_factory=dict)
    errors: List[Dict[str, Any]] = Field(default_factory=list)

    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict)

    # --- SPRINT 6.5: Run Manager Integration ---
    # PrivateAttr, Pydantic validasyonuna takılmaz ve serileştirilmez (JSON'a gitmez)
    _run_manager: Any = PrivateAttr(default=None)

    class Config:
        arbitrary_types_allowed = True

    def set_run_manager(self, manager: Any):
        """Inject the RunManager to handle file I/O operations."""
        self._run_manager = manager

    def log_trace(self, agent: str, inp: str, out: str, dur: float):
        """Log agent execution details to trace file via RunManager."""
        if self._run_manager:
            self._run_manager.log_agent_trace(agent, inp, out, dur)

    def save_to_disk(self, filename: str, content: str):
        """Save specific content to the artifacts folder on disk."""
        if self._run_manager:
            self._run_manager.save_artifact(filename, content)
        # Memory'de de tut
        self.artifacts[filename] = content

    def add_message(self, role: str, content: str, name: str = "System", **kwargs):
        """
        Add a message to the conversation history.
        Accepts extra arguments (like metadata) via **kwargs to prevent crashes.
        """
        msg = {
            "role": role,
            "content": content,
            "name": name,
            "timestamp": datetime.now().isoformat()
        }

        # Eğer metadata veya başka argümanlar geldiyse ekle
        if kwargs:
            msg["metadata"] = kwargs

        self.messages.append(msg)

    def add_artifact(self, key: str, value: Any, artifact_type: str = "text", metadata: Dict = None):
        """Store a generated artifact and auto-save to disk if possible."""
        self.artifacts[key] = value

        # SPRINT 6.5: Otomatik diske kaydetme (Eğer metinse)
        if self._run_manager and isinstance(value, str):
            # Dosya uzantısı yoksa .txt ekle (basit kontrol)
            filename = key if "." in key else f"{key}.txt"
            self._run_manager.save_artifact(filename, value)

        if metadata:
            if "artifact_meta" not in self.metadata:
                self.metadata["artifact_meta"] = {}
            self.metadata["artifact_meta"][key] = metadata

    def get_artifact(self, key: str, default: Any = None) -> Any:
        """Safely retrieve an artifact."""
        return self.artifacts.get(key, default)

    def add_error(self, error_type: str, message: str, details: Dict = None):
        """Log a system error."""
        self.errors.append({
            "type": error_type,
            "message": str(message),
            "details": details or {},
            "timestamp": datetime.now().isoformat()
        })

    def increment_step(self):
        """Move to the next execution step."""
        self.step += 1

    def to_dict(self) -> Dict[str, Any]:
        """Serialize state for storage/API."""
        return self.model_dump(mode='json')