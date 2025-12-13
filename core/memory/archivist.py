import json
import os
from pathlib import Path
from core.utils.logger import get_logger

logger = get_logger("Archivist")


class Archivist:
    """
    Proje seviyesinde kalıcı hafıza yöneticisi.
    Normalize edilmiş hata türleriyle 'runs/lessons.json' dosyasını yönetir.
    """

    def __init__(self):
        self.memory_file = Path("runs/lessons.json")
        self._ensure_memory_exists()

    def _ensure_memory_exists(self):
        if not self.memory_file.exists():
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.memory_file, "w", encoding="utf-8") as f:
                json.dump({"lessons": []}, f)

    def learn_lesson(self, error_type: str, solution: str):
        """
        Yeni bir dersi kaydeder.
        Hata tipini normalize eder (örn: 'SyntaxError: invalid syntax' -> 'SyntaxError')
        """
        try:
            # --- MICRO-FIX 2: Error Normalization ---
            # Hata mesajı çok uzunsa veya detay içeriyorsa sadece kökünü al
            clean_type = error_type.split(":")[0].strip()
            # ----------------------------------------

            with open(self.memory_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Mükerrer kayıt önleme
            entry = {"type": clean_type, "solution": solution}

            # Liste içinde var mı kontrol et (Birebir eşleşme)
            if entry not in data["lessons"]:
                data["lessons"].append(entry)

                with open(self.memory_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                logger.info(f"🧠 Persistent Memory: Learned new lesson for '{clean_type}'")
            else:
                logger.debug(f"🧠 Lesson for '{clean_type}' already exists.")

        except Exception as e:
            logger.error(f"Failed to save lesson: {e}")

    def recall_lessons(self) -> str:
        """Tüm dersleri string olarak döndürür."""
        try:
            if not self.memory_file.exists():
                return ""

            with open(self.memory_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not data["lessons"]:
                return ""

            lessons_str = "📚 PROJECT MEMORY (LESSONS LEARNED):\n"
            # Son 5 dersi getir
            for item in data["lessons"][-5:]:
                lessons_str += f"- Issue: {item['type']} -> Fix: {item['solution']}\n"

            return lessons_str
        except Exception:
            return ""