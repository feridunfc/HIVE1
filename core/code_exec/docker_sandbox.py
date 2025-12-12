# core/code_exec/docker_sandbox.py
import subprocess
import tempfile
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import time
import uuid
import logging
import threading  # ✅ EKLENDİ: Eksik import tamamlandı

# Projenizdeki mevcut modüller (varsayılan stub olarak bırakıldı)
try:
    from core.telemetry.metrics import metrics
    from core.telemetry.decorators import hive_task
    from core.config import settings
except ImportError:
    # Bağımsız çalışabilmesi için Mock yapılar
    class MockMetrics:
        def record_sandbox_execution(self, **kwargs): pass

        def increment_counter(self, *args, **kwargs): pass

        def set_gauge(self, *args, **kwargs): pass


    metrics = MockMetrics()


    def hive_task(name):
        def decorator(f): return f

        return decorator


    class Settings:
        pass


    settings = Settings()

logger = logging.getLogger("DockerSandbox")


class DockerSandbox:
    """
    Enterprise-grade secure execution environment for untrusted agent code.

    Features:
    - Robust Process Management: Handles timeouts and zombie containers securely.
    - Resource limits (CPU, memory)
    - Network isolation (no internet access)
    - File system isolation with read-only mounts
    - Multi-language support (Python, Bash, JavaScript)
    - Telemetry and metrics

    Security Model:
    1. No network access by default (--network=none)
    2. Limited resources (CPU/Memory/PIDs)
    3. Read-only filesystem except for /workspace and /tmp
    4. Timeout enforcement with guaranteed cleanup
    5. User namespace isolation (non-root execution)
    """

    def __init__(
            self,
            workspace_path: Optional[str] = None,
            image: str = "python:3.11-slim",
            timeout: int = 60,
            memory_limit: str = "512m",
            cpu_quota: int = 50000,  # 0.5 CPU (100000 = 1 CPU)
            network_disabled: bool = True,
            read_only_root: bool = True
    ):
        """
        Initialize the secure sandbox.
        """
        self.image = image
        self.timeout = timeout
        self.memory_limit = memory_limit
        self.cpu_quota = cpu_quota
        self.network_disabled = network_disabled
        self.read_only_root = read_only_root

        # Create temporary workspace if not provided
        if workspace_path:
            self.workspace_path = Path(workspace_path)
            self.workspace_path.mkdir(parents=True, exist_ok=True)
            self.is_temp_workspace = False
        else:
            self.workspace_path = Path(tempfile.mkdtemp(prefix="hive_sandbox_"))
            self.is_temp_workspace = True

        logger.info(f"Sandbox initialized: workspace={self.workspace_path}, image={image}")

        # Pull the image if not exists
        self._ensure_image()

    def _ensure_image(self):
        """Ensure Docker image is available locally."""
        try:
            subprocess.run(
                ["docker", "image", "inspect", self.image],
                capture_output=True,
                check=True
            )
        except subprocess.CalledProcessError:
            logger.info(f"Pulling Docker image: {self.image}")
            try:
                subprocess.run(
                    ["docker", "pull", self.image],
                    capture_output=True,
                    check=True,
                    timeout=300  # 5 minutes max for pull
                )
            except subprocess.TimeoutExpired:
                logger.error(f"Timeout pulling image: {self.image}")
                raise

    @hive_task(name="sandbox_execute")
    def execute(
            self,
            code: str,
            language: str = "python",
            dependencies: Optional[List[str]] = None,
            files: Optional[Dict[str, str]] = None,
            env_vars: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Execute code in secure Docker container.
        """
        start_time = time.time()
        execution_id = str(uuid.uuid4())

        logger.info(f"Executing {language} code in sandbox: {execution_id[:8]}")

        try:
            # Prepare workspace
            self._prepare_workspace(code, language, dependencies, files)

            # Build Docker command
            cmd = self._build_docker_command(execution_id, env_vars)

            # Execute with timeout
            result = self._run_docker_command(cmd)

            # Parse results
            execution_result = self._parse_execution_result(result, start_time)

            # Record metrics
            metrics.record_sandbox_execution(
                language=language,
                duration=execution_result["duration_seconds"],
                success=execution_result["success"],
                exit_code=execution_result.get("exit_code", 0)
            )

            return execution_result

        except Exception as e:
            logger.error(f"Sandbox execution failed: {e}")

            metrics.increment_counter(
                "sandbox_errors",
                tags={"error_type": type(e).__name__, "language": language}
            )

            return {
                "execution_id": execution_id,
                "success": False,
                "error": str(e),
                "stdout": "",
                "stderr": "",
                "duration_seconds": time.time() - start_time,
                "language": language,
                "exit_code": 1
            }
        finally:
            if self.is_temp_workspace:
                self._cleanup_workspace()

    def _prepare_workspace(
            self,
            code: str,
            language: str,
            dependencies: Optional[List[str]],
            files: Optional[Dict[str, str]]
    ):
        """Prepare workspace with code and dependencies."""
        main_file = self.workspace_path / f"main.{self._get_file_extension(language)}"
        main_file.write_text(code, encoding="utf-8")

        if language == "python" and dependencies:
            req_file = self.workspace_path / "requirements.txt"
            req_file.write_text("\n".join(dependencies), encoding="utf-8")

        if language == "javascript" and dependencies:
            package_json = {
                "name": "sandbox-execution",
                "version": "1.0.0",
                "dependencies": {dep.split("==")[0]: dep.split("==")[1] if "==" in dep else "latest"
                                 for dep in dependencies}
            }
            package_file = self.workspace_path / "package.json"
            package_file.write_text(json.dumps(package_json, indent=2), encoding="utf-8")

        if files:
            for filename, content in files.items():
                file_path = self.workspace_path / filename
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text(content, encoding="utf-8")

    def _build_docker_command(self, execution_id: str, env_vars: Optional[Dict[str, str]]) -> List[str]:
        """Build Docker run command with security constraints."""
        cmd = [
            "docker", "run",
            "--rm",
            f"--name=hive_sandbox_{execution_id[:8]}",  # İsim formatı burada
            f"--memory={self.memory_limit}",
            f"--memory-swap={self.memory_limit}",
            f"--cpu-quota={self.cpu_quota}",
            f"--cpuset-cpus=0",
            "--pids-limit=100",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            f"--workdir=/workspace",
            f"--volume={self.workspace_path}:/workspace:rw",
        ]

        if self.network_disabled:
            cmd.append("--network=none")
        else:
            cmd.append("--network=bridge")

        if self.read_only_root:
            cmd.append("--read-only")
            cmd.extend([
                "--tmpfs=/tmp:rw,noexec,nosuid,size=100m",
                "--tmpfs=/run:rw,noexec,nosuid,size=10m"
            ])

        if env_vars:
            for key, value in env_vars.items():
                cmd.extend(["-e", f"{key}={value}"])

        cmd.extend([
            "-e", "PYTHONUNBUFFERED=1",
            "-e", "NODE_ENV=production",
            "-e", "DEBIAN_FRONTEND=noninteractive"
        ])

        if self.image.startswith("python:") or self.image.startswith("node:"):
            cmd.extend(["-u", "1000:1000"])

        cmd.extend(["--stop-timeout", str(self.timeout)])
        cmd.append(self.image)

        return cmd

    def _run_docker_command(self, cmd: List[str]) -> Tuple[str, str, int]:
        """
        Execute Docker command with robust timeout handling and cleanup.
        """
        # 🔧 ENTERPRISE FIX 1: Robust Container Name Parsing
        # CLI formatının değişme ihtimaline karşı (ör: --name=X veya --name X)
        container_name = None
        for i, arg in enumerate(cmd):
            if arg == "--name" and i + 1 < len(cmd):
                container_name = cmd[i + 1]
                break
            elif arg.startswith("--name="):
                container_name = arg.split("=", 1)[1]
                break

        # Determine execution command based on file type
        exec_file = self.workspace_path / "main.py"
        if exec_file.exists():
            exec_cmd = ["python", "/workspace/main.py"]
        elif (self.workspace_path / "main.sh").exists():
            exec_cmd = ["bash", "/workspace/main.sh"]
        elif (self.workspace_path / "main.js").exists():
            exec_cmd = ["node", "/workspace/main.js"]
        else:
            raise ValueError("No executable main file found")

        # Install dependencies if needed (Note: In strict mode, consider building a custom image)
        if (self.workspace_path / "requirements.txt").exists():
            install_cmd = cmd + ["pip", "install", "-r", "/workspace/requirements.txt", "--quiet"]
            try:
                subprocess.run(
                    install_cmd,
                    capture_output=True,
                    text=True,
                    timeout=min(self.timeout, 30),
                    check=False
                )
            except subprocess.TimeoutExpired:
                logger.warning("Dependency installation timed out")

        final_cmd = cmd + exec_cmd
        logger.debug(f"Executing Docker command: {' '.join(final_cmd)}")

        try:
            result = subprocess.run(
                final_cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                encoding="utf-8",
                errors="ignore"
            )
            return result.stdout, result.stderr, result.returncode

        except subprocess.TimeoutExpired:
            # 🔧 ENTERPRISE FIX 2: Guaranteed Cleanup with Logging
            logger.warning(f"Execution timed out ({self.timeout}s). Attempting to kill container: {container_name}")

            if container_name:
                try:
                    subprocess.run(
                        ["docker", "kill", container_name],
                        capture_output=True,
                        timeout=5  # Docker daemon takılırsa script sonsuza kadar beklemesin
                    )
                    logger.info(f"Container {container_name} killed successfully.")
                except subprocess.TimeoutExpired:
                    logger.critical(f"Failed to kill container {container_name}: Docker command timed out!")
                except Exception as e:
                    logger.error(f"Failed to kill container {container_name}: {e}")

            raise TimeoutError(f"Execution timed out after {self.timeout} seconds")

    def _parse_execution_result(self, result: Tuple[str, str, int], start_time: float) -> Dict[str, Any]:
        """Parse Docker execution results."""
        stdout, stderr, exit_code = result
        duration = time.time() - start_time

        success = exit_code == 0
        error_type = None

        if "MemoryError" in stdout or "MemoryError" in stderr:
            error_type = "memory_limit"
        elif "Timeout" in stderr or "timeout" in stderr.lower():
            error_type = "timeout"
        elif "Permission denied" in stderr:
            error_type = "permission_denied"
        elif exit_code == 137:  # SIGKILL (OOM or Manual Kill)
            error_type = "oom_killed"

        return {
            "success": success,
            "exit_code": exit_code,
            "stdout": stdout[:10000],
            "stderr": stderr[:10000],
            "duration_seconds": round(duration, 2),
            "error_type": error_type,
            "truncated": len(stdout) > 10000 or len(stderr) > 10000
        }

    def _get_file_extension(self, language: str) -> str:
        extensions = {
            "python": "py",
            "bash": "sh",
            "shell": "sh",
            "javascript": "js",
            "node": "js",
            "typescript": "ts"
        }
        return extensions.get(language.lower(), "txt")

    def _cleanup_workspace(self):
        import shutil
        try:
            if self.workspace_path.exists():
                shutil.rmtree(self.workspace_path)
                logger.debug(f"Cleaned up workspace: {self.workspace_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup workspace: {e}")

    def execute_multi_language(self, code_blocks: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Execute multiple code blocks in different languages sequentially.
        """
        results = []
        for i, block in enumerate(code_blocks):
            language = block.get("language", "python")
            code = block.get("code", "")
            dependencies = block.get("dependencies")
            files = block.get("files")

            logger.info(f"Executing block {i + 1}/{len(code_blocks)} in {language}")

            result = self.execute(
                code=code,
                language=language,
                dependencies=dependencies,
                files=files
            )
            result["block_index"] = i
            result["block_language"] = language

            results.append(result)

            if not result["success"] and block.get("stop_on_error", True):
                break

        return results


class SandboxManager:
    """
    Manages multiple sandbox instances with thread-safe pooling.
    """

    def __init__(self, max_sandboxes: int = 5):
        self.max_sandboxes = max_sandboxes
        self.active_sandboxes: List[DockerSandbox] = []
        self._lock = threading.RLock()  # ✅ Threading importu ile çalışır hale geldi

    def get_sandbox(self, workspace_path: Optional[str] = None) -> DockerSandbox:
        """Get or create a sandbox instance."""
        with self._lock:
            for sandbox in self.active_sandboxes:
                if not sandbox.is_temp_workspace and sandbox.workspace_path == Path(workspace_path or ""):
                    return sandbox

            if len(self.active_sandboxes) >= self.max_sandboxes:
                raise RuntimeError(f"Maximum sandboxes ({self.max_sandboxes}) reached")

            sandbox = DockerSandbox(workspace_path=workspace_path)
            self.active_sandboxes.append(sandbox)

            metrics.set_gauge("active_sandboxes", len(self.active_sandboxes))
            return sandbox

    def cleanup(self):
        """Cleanup all sandboxes."""
        with self._lock:
            for sandbox in self.active_sandboxes:
                if sandbox.is_temp_workspace:
                    sandbox._cleanup_workspace()
            self.active_sandboxes.clear()
            metrics.set_gauge("active_sandboxes", 0)


# Singleton instance
sandbox_manager = SandboxManager()