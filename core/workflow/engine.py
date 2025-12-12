from typing import Dict, Any, Callable, List, Optional
from core.graph_engine.state import NeuralState
from core.utils.logger import get_logger

logger = get_logger("WorkflowEngine")


class WorkflowNode:
    def __init__(self, name: str, action: Callable, metadata: Dict = None):
        self.name = name
        self.action = action
        self.metadata = metadata or {}


class WorkflowGraph:
    """
    A Directed Acyclic Graph (DAG) engine for managing complex agent flows.
    Inspired by LangGraph but adapted for Project Hive.
    """

    def __init__(self):
        self.nodes: Dict[str, WorkflowNode] = {}
        self.edges: Dict[str, List[str]] = {}
        self.entry_point: Optional[str] = None
        self.conditional_edges: Dict[str, Callable[[NeuralState], str]] = {}

    def add_node(self, name: str, action: Callable):
        self.nodes[name] = WorkflowNode(name, action)
        if not self.edges.get(name):
            self.edges[name] = []

    def set_entry_point(self, name: str):
        self.entry_point = name

    def add_edge(self, start_node: str, end_node: str):
        if start_node in self.nodes and end_node in self.nodes:
            self.edges[start_node].append(end_node)

    def add_conditional_edges(self, start_node: str, router_function: Callable):
        """
        Adds dynamic routing logic. The router_function returns the name of the next node.
        """
        self.conditional_edges[start_node] = router_function

    async def run(self, initial_state: NeuralState) -> NeuralState:
        current_node_name = self.entry_point
        state = initial_state

        logger.info(f"🚀 Workflow started at {current_node_name}")

        while current_node_name:
            node = self.nodes.get(current_node_name)
            if not node:
                break

            # 1. Execute Node Action
            try:
                logger.info(f"▶️ Executing Node: {current_node_name}")

                # Action bir Agent olabilir (execute metodu varsa)
                if hasattr(node.action, 'execute'):
                    state = await node.action.execute(state)
                # Action bir fonksiyon olabilir
                elif callable(node.action):
                    res = await node.action(state)
                    if isinstance(res, NeuralState):
                        state = res
            except Exception as e:
                logger.error(f"Error in node {current_node_name}: {e}")
                state.add_error("workflow_error", str(e))
                break

            # 2. Determine Next Node
            next_node = None

            # Check conditional edges first
            if current_node_name in self.conditional_edges:
                router = self.conditional_edges[current_node_name]
                next_node = router(state)
                logger.info(f"🔀 Conditional Route: {current_node_name} -> {next_node}")

            # If no condition, take the first static edge
            elif self.edges[current_node_name]:
                next_node = self.edges[current_node_name][0]

            current_node_name = next_node

            if not current_node_name:
                logger.info("🏁 Workflow End")

        return state
# Workflow engine placeholder
