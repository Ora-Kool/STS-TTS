from fastapi import FastAPI
from pydantic import BaseModel
from .bot_engine import agora_service
import uvicorn

app = FastAPI(title="Agora Triage Layer")

class TriageRequest(BaseModel):
    channel_name: str
    patient_uid: int

@app.post("/start_triage")
def start_triage(request: TriageRequest):
    """
    Called by your backend when a patient starts a call.
    This spins up a bot in that channel.
    """
    success = agora_service.start_bot(request.channel_name)
    if success:
        return {"status": "ok", "message": f"Bot joined {request.channel_name}"}
    return {"status": "error"}

@app.post("/stop_triage")
def stop_triage(request: TriageRequest):
    agora_service.stop_bot(request.channel_name)
    return {"status": "ok", "message": "Bot left"}

if __name__ == "__main__":
    # We run this on a different port (e.g., 8001) to separate it from the Whispher API
    uvicorn.run(app, host="0.0.0.0", port=8001)
