import difflib
import ast


class SemanticDiff:
    """
    İki kod arasındaki farkı 'Unified Diff' formatında çıkarır.
    Debugger'ın yaptığı cerrahi değişikliği raporlaması için kullanılır.
    """

    @staticmethod
    def get_diff(old_code: str, new_code: str) -> str:
        try:
            # Satır satır parçala
            old_lines = old_code.splitlines()
            new_lines = new_code.splitlines()

            # Diff oluştur
            diff = difflib.unified_diff(
                old_lines,
                new_lines,
                fromfile='Before (Broken)',
                tofile='After (Fixed)',
                lineterm=''
            )

            diff_text = "\n".join(diff)
            return diff_text if diff_text else "No semantic changes detected."

        except Exception as e:
            return f"Error generating diff: {e}"