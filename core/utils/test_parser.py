import re
from dataclasses import dataclass


@dataclass
class ErrorDiagnosis:
    error_type: str
    message: str
    file: str
    line: int
    context: str


class TestFailureClassifier:
    """
    Algı Katmanı: Pytest ve Python Traceback çıktılarını analiz eder.
    Robust Regex desteği ile dosya ve satır numarasını kaçırmaz.
    """

    @staticmethod
    def classify(output: str) -> ErrorDiagnosis:
        diagnosis = ErrorDiagnosis(
            error_type="UnknownError",
            message="Could not parse error details.",
            file="unknown",
            line=0,
            context="General Failure"
        )

        # 1. Hata Tipini ve Mesajı Yakala
        error_pattern = re.search(r"E\s+([a-zA-Z]+Error):\s+(.*)", output)
        if not error_pattern:
            # Standart Python Traceback son satırı (Fallback)
            error_pattern = re.search(r"([a-zA-Z]+Error):\s+(.*)", output.splitlines()[-1] if output else "")

        if error_pattern:
            diagnosis.error_type = error_pattern.group(1)
            diagnosis.message = error_pattern.group(2)

        # 2. Dosya ve Satır Bilgisini Yakala (Pytest Short Format)
        # Örnek: "app.py:10: AssertionError"
        location_pattern = re.search(r"([a-zA-Z0-9_]+\.py):(\d+):", output)
        if location_pattern:
            diagnosis.file = location_pattern.group(1)
            diagnosis.line = int(location_pattern.group(2))
        else:
            # --- MİKRO-İYİLEŞTİRME: Standart Traceback Formatı ---
            # Örnek: File "/app/app.py", line 42, in my_func
            alt_location_pattern = re.search(r'File ".*?([a-zA-Z0-9_]+\.py)", line (\d+)', output)
            if alt_location_pattern:
                diagnosis.file = alt_location_pattern.group(1)
                diagnosis.line = int(alt_location_pattern.group(2))
            # -----------------------------------------------------

        # 3. Bağlam Analizi
        if diagnosis.error_type == "AssertionError":
            diagnosis.context = "Logic Failure: The code produced an unexpected result."
        elif diagnosis.error_type == "SyntaxError":
            diagnosis.context = "Grammar Failure: The code cannot be parsed."
        elif diagnosis.error_type in ["ImportError", "ModuleNotFoundError"]:
            diagnosis.context = "Dependency Failure: Missing libraries or wrong paths."
        elif diagnosis.error_type == "AttributeError":
            diagnosis.context = "Interface Failure: Object is missing an expected method/property."
        elif diagnosis.error_type == "TypeError":
            diagnosis.context = "Type Mismatch: Wrong data type passed to function/operation."
        elif diagnosis.error_type == "NameError":
            diagnosis.context = "Reference Failure: Variable used before declaration."
        elif diagnosis.error_type == "IndexError":
            diagnosis.context = "Data Structure Failure: Accessing out-of-bounds index."

        return diagnosis