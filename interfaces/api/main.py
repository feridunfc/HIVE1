from fastapi import FastAPI
from pydantic import BaseModel
try:
    from core.graph_engine.state import NeuralState
except ImportError:
    # Fallback for dev environment path issues
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parents[2]))
    from core.graph_engine.state import NeuralState

app = FastAPI(title="PROJECT_HIVE API", version="15.0")

class RunRequest(BaseModel):
    goal: str
    mode: str = "t0"

@app.get("/")
def root():
    return {"status": "online", "system": "Neural Hive V15"}

@app.post("/run")
def run_pipeline(req: RunRequest):
    state = NeuralState(goal=req.goal, mode=req.mode)
    return {"run_id": state.run_id, "status": "queued"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
