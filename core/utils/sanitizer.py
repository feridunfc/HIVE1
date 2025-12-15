import re
import ast
from core.utils.logger import get_logger

logger = get_logger("OutputSanitizer")


class SecurityVisitor(ast.NodeVisitor):
    def __init__(self, allow_subprocess: bool = False):
        self.allow_subprocess = allow_subprocess
        # Mutlak Yasaklar
        self.absolute_forbidden = {'eval', 'exec', 'compile', 'globals', 'locals', 'pickle', 'xmlrpc'}
        # Koşullu Yasaklar
        self.conditional_forbidden = {'subprocess'}

    def visit_Call(self, node):
        func_name = ""
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            func_name = node.func.attr

        if func_name in self.absolute_forbidden:
            raise ValueError(f"Security Risk: Usage of '{func_name}()' is strictly forbidden.")
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            root = alias.name.split('.')[0]
            if root in self.absolute_forbidden:
                raise ValueError(f"Security Risk: Import of '{root}' is strictly forbidden.")

            if root in self.conditional_forbidden and not self.allow_subprocess:
                raise ValueError(f"Security Risk: Import of '{root}' is forbidden in this context.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        if node.module:
            root = node.module.split('.')[0]
            if root in self.absolute_forbidden:
                raise ValueError(f"Security Risk: Import from '{root}' is strictly forbidden.")
            if root in self.conditional_forbidden and not self.allow_subprocess:
                raise ValueError(f"Security Risk: Import from '{root}' is forbidden in this context.")
        self.generic_visit(node)


class OutputSanitizer:
    @staticmethod
    def clean_code(text: str, allow_subprocess: bool = False) -> str:  # <-- İşte eksik olan parametre buydu!
        # Regex clean
        pattern = r"```(?:python)?\s*(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        code = max(matches, key=len) if matches else text

        code = re.sub(r"[├└│─]+", "", code)
        code = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", code)
        code = code.strip()

        try:
            tree = ast.parse(code)
            # Parametreyi iletiyoruz
            validator = SecurityVisitor(allow_subprocess=allow_subprocess)
            validator.visit(tree)
            return code
        except ValueError as e:
            if "Security Risk" in str(e):
                logger.error(f"🛑 SECURITY VIOLATION BLOCKED: {e}")
                raise e
            return code
        except Exception as e:
            logger.error(f"❌ Sanitizer Error: {e}")
            return code