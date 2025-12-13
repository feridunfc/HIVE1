import re


class OutputSanitizer:
    """
    LLM çıktılarındaki gürültüyü temizler.
    Kod bloklarını ayıklar ve geçersiz karakterleri uçurur.
    """

    @staticmethod
    def clean_code(text: str) -> str:
        # 1. Markdown Code Fence (```python ... ```) Yakala
        # DOTALL bayrağı sayesinde newlines dahil eşleşir
        pattern = r"```(?:python)?\s*(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            # En uzun bloğu al (Genelde asıl kod en uzun olandır)
            code = max(matches, key=len)
        else:
            # Eğer code fence yoksa, ham metni al ama temizle
            code = text

        # 2. Tree Structure Karakterlerini Temizle (ASCII Art)
        # Bu karakterler python kodunda syntax hatası yapar
        garbage_chars = ["├", "└", "│", "─", "├──", "└──"]
        for char in garbage_chars:
            code = code.replace(char, "")

        # 3. Gereksiz Boşlukları Al
        return code.strip()

    @staticmethod
    def clean_filename(text: str) -> str:
        """Dosya isimlerindeki gürültüyü temizler."""
        clean = re.sub(r'[<>:"/\\|?*]', '', text)
        return clean.strip()