# core/graph_engine/state.py
from __future__ import annotations
import uuid
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class NeuralState(BaseModel):
    """
    Shared state object for the Neural Graph Engine.
    Acts as the 'short-term memory' for the swarm.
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

    class Config:
        arbitrary_types_allowed = True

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
        """Store a generated artifact (code, document, etc.)."""
        self.artifacts[key] = value
        # İstenirse artifact metadata'sı ana metadata'ya veya ayrı bir yere de eklenebilir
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