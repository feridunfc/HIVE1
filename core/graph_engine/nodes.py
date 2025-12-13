from core.graph_engine.state import NeuralState

# --- COMPATIBILITY FIX ---
try:
    from core.graph_engine.node import BaseNode
except ImportError:
    pass
# -------------------------

async def product_manager_node(state: NeuralState) -> NeuralState:
    from agents.cognitive.product_agent import ProductManager
    agent = ProductManager()
    return await agent.execute(state)

async def tech_researcher_node(state: NeuralState) -> NeuralState:
    from agents.cognitive.researcher_agent import TechResearcher
    agent = TechResearcher()
    return await agent.execute(state)

async def system_architect_node(state: NeuralState) -> NeuralState:
    # BURASI DÜZELTİLDİ: ArchitectAgent -> SystemArchitect
    from agents.cognitive.architect_agent import SystemArchitect
    agent = SystemArchitect()
    return await agent.execute(state)

async def dev_agent_node(state: NeuralState) -> NeuralState:
    from agents.technical.dev_agent import DevAgent
    agent = DevAgent()
    return await agent.execute(state)

async def tester_agent_node(state: NeuralState) -> NeuralState:
    from agents.technical.tester_agent import TesterAgent
    agent = TesterAgent()
    return await agent.execute(state)

async def debugger_agent_node(state: NeuralState) -> NeuralState:
    from agents.technical.debugger_agent import DebuggerAgent
    agent = DebuggerAgent()
    return await agent.execute(state)