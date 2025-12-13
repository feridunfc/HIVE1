import argparse
import asyncio
import sys
import os
import time  # <-- EKLENDİ
from dotenv import load_dotenv

# 1. Config Yükleme
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.append(project_root)

env_path = os.path.join(project_root, '.env')
load_dotenv(env_path)

if not os.getenv("OPENAI_API_KEY") and not os.getenv("GEMINI_API_KEY"):
    print("⚠️ UYARI: Ne OpenAI ne de Gemini anahtarı bulundu. Sistem sadece Local (Ollama) modunda çalışabilir.")

from core.utils.logger import get_logger
from core.utils.fs_manager import RunManager

try:
    from pipelines.t0_velocity_pipeline import T0VelocityPipeline
    from pipelines.t1_fortress_pipeline import T1FortressPipeline
except ImportError as e:
    print(f"❌ Kritik Import Hatası: {e}")
    sys.exit(1)

logger = get_logger("HiveCLI")


class HiveCLI:
    def __init__(self):
        self.parser = argparse.ArgumentParser(
            description="🐝 PROJECT_HIVE Enterprise CLI",
            usage="python interfaces/cli/hive_cli.py <command> [options]"
        )
        self.subparsers = self.parser.add_subparsers(dest="command", help="Available commands")
        self._setup_commands()

    def _setup_commands(self):
        run_parser = self.subparsers.add_parser("run", help="Execute a pipeline")
        run_parser.add_argument("mode", choices=["t0", "t1"], help="Pipeline mode")
        run_parser.add_argument("--goal", "-g", required=True, help="Main goal")

    async def run_pipeline(self, args):
        start_time = time.time()  # <-- KRONOMETRE BAŞLAT

        print(f"\n🐝 PROJECT_HIVE: Initializing {args.mode.upper()} Pipeline...")
        print(f"🎯 Goal: {args.goal}")

        run_manager = RunManager(goal_preview=args.goal)
        print(f"📁 Run Directory: {run_manager.base_dir}")
        print(f"📜 Trace Log: {run_manager.router_log_path}")

        cloud_model = os.getenv("DEFAULT_CLOUD_MODEL", "Unknown")
        print(f"☁️ Cloud Model: {cloud_model}")

        try:
            if args.mode == "t0":
                pipeline = T0VelocityPipeline()
            elif args.mode == "t1":
                pipeline = T1FortressPipeline()
            else:
                raise ValueError("Unknown pipeline mode")

            state = await pipeline.run(args.goal, run_manager=run_manager)

            # --- SPRINT 6.5.2 METRICS ---
            duration = time.time() - start_time

            metrics = {
                "run_id": state.run_id,
                "goal": args.goal,
                "final_status": state.metadata.get("final_status", "UNKNOWN"),
                "duration_seconds": round(duration, 2),
                "retry_count": state.metadata.get("retry_count", 0),
                "total_steps": state.step,
                "cloud_model": cloud_model,
                "artifacts_created": list(state.artifacts.keys())
            }

            saved_metrics_path = run_manager.save_metrics(metrics)

            print("\n" + "=" * 50)
            print(f"✨ RUN COMPLETED ({metrics['final_status']})")
            print("=" * 50)
            print(f"📊 Metrics Saved: {saved_metrics_path}")
            print(f"⏱️ Duration: {duration:.2f}s | 🔄 Retries: {metrics['retry_count']}")
            print(f"📂 Artifacts: {list(state.artifacts.keys())}")

            if "generated_code" in state.artifacts:
                print(f"💻 Code Saved to: {run_manager.artifacts_dir}")

        except Exception as e:
            logger.error(f"Pipeline failed: {e}")
            print(f"\n❌ FATAL ERROR: {e}")

    async def main(self):
        args = self.parser.parse_args()
        if args.command == "run":
            await self.run_pipeline(args)
        else:
            self.parser.print_help()


if __name__ == "__main__":
    cli = HiveCLI()
    asyncio.run(cli.main())