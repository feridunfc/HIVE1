import sys
import asyncio
import os
from pathlib import Path

# Add project root to sys.path
current_path = Path(__file__).resolve()
project_root = current_path.parents[2]
sys.path.insert(0, str(project_root))

from core.graph_engine.engine import GraphEngine
from core.graph_engine.node import BaseNode
from core.graph_engine.state import NeuralState

class DemoNode(BaseNode):
    async def run(self, state):
        state.add_message("system", f"Processed by {self.name}")
        return state

async def main():
    if len(sys.argv) < 2:
        print("Usage: python hive_cli.py <goal>")
        return

    goal = sys.argv[1]
    state = NeuralState(goal=goal)

    engine = GraphEngine()
    engine.register_node(DemoNode("Supervisor"))
    engine.register_node(DemoNode("Architect"))
    engine.register_node(DemoNode("Developer"))

    engine.add_edge("Supervisor", "Architect")
    engine.add_edge("Architect", "Developer")
    engine.set_start("Supervisor")

    await engine.execute(state)

if __name__ == "__main__":
    asyncio.run(main())
