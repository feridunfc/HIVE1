import io
import tarfile
import time
import docker
from dataclasses import dataclass
from core.utils.logger import get_logger

logger = get_logger("Skill.SecureSandbox")


@dataclass
class ExecutionLimits:
    cpu_quota: int = 50000  # 0.5 CPU
    memory_mb: int = 128  # 128MB RAM
    timeout_seconds: int = 30
    network_disabled: bool = True
    pids_limit: int = 50


class ExecutionResult:
    def __init__(self, stdout: str, stderr: str, exit_code: int):
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code


class SecureSandbox:
    """
    Enterprise Secure Sandbox v2.2 (Unified)
    - Merges 'SandboxRunner' logic with 'SecureSandbox' interface.
    - Fixes 404 Race Conditions.
    - Implements Resource Limits.
    """

    def __init__(self, limits: ExecutionLimits = None):
        self.limits = limits or ExecutionLimits()
        self.client = None
        self.docker_available = False
        self.image = "python:3.11-slim"

        try:
            self.client = docker.from_env()
            self.client.ping()
            self._ensure_image()
            self.docker_available = True
            logger.info("🐳 Enterprise Docker Sandbox is READY.")
        except Exception as e:
            logger.warning(f"⚠️ Docker unavailable: {e}")
            self.docker_available = False

    def _ensure_image(self):
        try:
            self.client.images.get(self.image)
        except docker.errors.ImageNotFound:
            logger.info(f"Pulling sandbox image {self.image}...")
            self.client.images.pull(self.image)

    def _copy_to_container(self, container, src_content, dst_path):
        tar_stream = io.BytesIO()
        with tarfile.open(fileobj=tar_stream, mode='w') as tar:
            data = src_content.encode('utf-8')
            tar_info = tarfile.TarInfo(name=dst_path)
            tar_info.size = len(data)
            tar_info.mtime = time.time()
            tar.addfile(tar_info, io.BytesIO(data))
        tar_stream.seek(0)
        container.put_archive(path='/app', data=tar_stream)

    # TesterAgent bu metodu 'run_code' olarak çağırıyor!
    def run_code(self, code: str) -> ExecutionResult:
        if not self.docker_available:
            return ExecutionResult("", "Simulation: Docker Not Found", -1)

        container = None
        try:
            # 1. Konteyneri Başlat
            container = self.client.containers.run(
                image=self.image,
                command="tail -f /dev/null",
                working_dir="/app",
                mem_limit=f"{self.limits.memory_mb}m",
                cpu_quota=self.limits.cpu_quota,
                network_mode="none" if self.limits.network_disabled else "bridge",
                pids_limit=self.limits.pids_limit,
                detach=True
            )

            # 🔥 Race Condition Fix (404 Hatası Önleyici)
            time.sleep(1)
            container.reload()

            if container.status != 'running':
                return ExecutionResult("", f"Container failed to start. Status: {container.status}", 1)

            # 2. Dosyayı Kopyala
            self._copy_to_container(container, code, "script.py")

            # 3. Çalıştır (Demux ile Stdout/Stderr ayır)
            exec_result = container.exec_run(
                cmd="python script.py",
                workdir="/app",
                demux=True
            )

            stdout_bytes, stderr_bytes = exec_result.output
            stdout = stdout_bytes.decode('utf-8', errors='replace') if stdout_bytes else ""
            stderr = stderr_bytes.decode('utf-8', errors='replace') if stderr_bytes else ""

            return ExecutionResult(stdout, stderr, exec_result.exit_code)

        except Exception as e:
            logger.error(f"❌ Sandbox Runtime Error: {e}")
            return ExecutionResult("", str(e), -1)
        finally:
            if container:
                try:
                    container.remove(force=True)
                except:
                    pass