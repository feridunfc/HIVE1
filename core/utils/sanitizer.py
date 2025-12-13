import re
import ast
from core.utils.logger import get_logger

logger = get_logger("OutputSanitizer")


class SecurityVisitor(ast.NodeVisitor):
    """
    AST Security Analyst.
    Checks for dangerous functions and imports (including sub-modules).
    """

    def __init__(self):
        self.dangerous_functions = {'eval', 'exec', 'compile', 'globals', 'locals'}
        self.forbidden_imports = {'telnetlib', 'ftplib', 'pickle', 'xmlrpc', 'subprocess'}

    def visit_Call(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in self.dangerous_functions:
            raise ValueError(f"Security Risk: Direct usage of '{node.func.id}()' is forbidden.")
        elif isinstance(node.func, ast.Attribute) and node.func.attr in self.dangerous_functions:
            raise ValueError(f"Security Risk: Attribute usage of '.{node.func.attr}()' is forbidden.")
        self.generic_visit(node)

    def visit_Import(self, node):
        for alias in node.names:
            # --- MİKRO-FIX: Submodule Bypass (subprocess.run) ---
            root_module = alias.name.split('.')[0]
            if root_module in self.forbidden_imports:
                raise ValueError(f"Security Risk: Import of '{alias.name}' is forbidden.")
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        # From importlarda zaten module adı başta gelir ama yine de garantiye alalım
        if node.module and node.module.split('.')[0] in self.forbidden_imports:
            raise ValueError(f"Security Risk: Import from '{node.module}' is forbidden.")
        self.generic_visit(node)


class OutputSanitizer:
    """
    Enterprise Quality Gate v3.1 (Hard Stop + Import Fix)
    """

    @staticmethod
    def clean_code(text: str) -> str:
        # Regex clean...
        pattern = r"```(?:python)?\s*(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        code = max(matches, key=len) if matches else text

        code = re.sub(r"[├└│─]+", "", code)
        code = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", code)
        code = code.strip()

        try:
            tree = ast.parse(code)

            # A. Security Check (Hard Gate)
            validator = SecurityVisitor()
            validator.visit(tree)

            # B. Auto-Format
            try:
                formatted_code = ast.unparse(tree)
            except AttributeError:
                formatted_code = code

            return formatted_code

        except ValueError as e:
            # HARD STOP: Güvenlik İhlali
            if "Security Risk" in str(e):
                logger.error(f"🛑 SECURITY VIOLATION BLOCKED: {e}")
                raise e

            logger.warning(f"⚠️ Value Error: {e}")
            return code

        except SyntaxError as e:
            logger.warning(f"⚠️ Syntax Error: {e}")
            return code

        except Exception as e:
            logger.error(f"❌ Sanitizer Critical Error: {e}")
            return code