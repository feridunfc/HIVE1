import json
import os
import uuid
from typing import List, Dict, Any
from datetime import datetime
from core.utils.logger import get_logger
from difflib import SequenceMatcher

logger = get_logger("Archivist")
MEMORY_FILE = "/app/data/strategy_memory.json"


class Archivist:
    """
    Archivist v1.1 (Selective Memory)
    Features:
    - High similarity threshold (>0.7)
    - Noise filtering (min length > 20)
    - Strict archival policy placeholders
    """

    def __init__(self):
        self._ensure_memory_file()

    def _ensure_memory_file(self):
        if not os.path.exists("/app/data"):
            try:
                os.makedirs("/app/data")
            except FileExistsError:
                pass
        if not os.path.exists(MEMORY_FILE):
            with open(MEMORY_FILE, 'w') as f:
                json.dump([], f)

    def archive_success(self, goal: str, plan: List[str]):
        """Saves a strategy if it's unique and high quality."""
        # TODO: Implement stricter success criteria (e.g. check for 'forced_pass' flag from Tester)
        # to prevent archiving false positives or weak tests.

        try:
            with open(MEMORY_FILE, 'r') as f:
                memory = json.load(f)

            # Duplikasyon Kontrolü
            for entry in memory:
                if entry.get('goal') == goal:
                    return

            entry = {
                "id": str(uuid.uuid4()),
                "goal": goal,
                "plan": plan,
                "timestamp": datetime.now().isoformat(),
                "version": "1.1"
            }

            memory.append(entry)

            with open(MEMORY_FILE, 'w') as f:
                json.dump(memory, f, indent=2)

            logger.info(f"💾 Strategy Archived: '{goal[:40]}...' ({len(plan)} steps)")

        except Exception as e:
            logger.error(f"Archival failed: {e}")

    def retrieve_relevant_plan(self, current_goal: str) -> List[str]:
        """Returns a proven plan if a highly similar goal exists."""
        # Noise Filtering: Çok kısa hedefler için hafızayı yorma
        if len(current_goal) < 20:
            return []

        try:
            with open(MEMORY_FILE, 'r') as f:
                memory = json.load(f)

            best_match = None
            highest_ratio = 0.0

            for entry in memory:
                ratio = SequenceMatcher(None, current_goal.lower(), entry['goal'].lower()).ratio()

                # SIKI EŞİK DEĞERİ (Stricter Threshold)
                if ratio > 0.7 and ratio > highest_ratio:
                    highest_ratio = ratio
                    best_match = entry['plan']

            if best_match:
                logger.info(f"🧠 Memory Hit! Recalled strategy with {int(highest_ratio * 100)}% similarity.")
                return best_match

            return []

        except Exception as e:
            logger.error(f"Memory retrieval failed: {e}")
            return []