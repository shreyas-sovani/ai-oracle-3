import os
import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from uagents import Agent, Model
from pydantic import BaseModel

# --- Load Environment Variables ---
load_dotenv()

# --- Data Models for API Layer (Pydantic) ---
# These models validate the data coming from the frontend
class APIProphecyRequest(BaseModel):
    question: str
    personality: str

class APIStorageRequest(BaseModel):
    question: str
    personality: str
    prophecy: str
    inputs: dict


# --- Data Models for uAgent Communication (must match oracle_agent.py) ---
class ProphecyRequest(Model):
    question: str
    personality: str

class ProphecyResponse(Model):
    prophecy: str
    inputs: dict

class StorageRequest(Model):
    question: str
    personality: str
    prophecy: str
    inputs: dict

class StorageResponse(Model):
    cid: str
    success: bool


# --- Configuration ---
# IMPORTANT: This address will be printed when you run oracle_agent.py.
# We will copy/paste the real address here before we run this server.
ORACLE_AGENT_ADDRESS = "agent1qg6d93tz6u9wm9wfgnnrxzcuuqdvuee80yefuee0gzkqm5vk0rgn555chrd" # Placeholder


# --- FastAPI App Setup ---
app = FastAPI(
    title="AI Oracle of Oddities API",
    description="An API to bridge the frontend with the ASI Oracle Agent.",
    version="1.0.0"
)

# Configure CORS to allow the React frontend to communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # The default Vite dev server address
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create a "client" agent that will talk to our main oracle agent
# This agent doesn't need to be saved or run separately.
api_client = Agent(name="api_client", seed="a_secret_api_client_seed_phrase")


# --- API Endpoints ---
@app.post("/get-prophecy", response_model=ProphecyResponse)
async def get_prophecy(request: APIProphecyRequest):
    """Receives a question from the frontend and forwards it to the Oracle Agent."""
    try:
        response = await api_client.query(
            destination=ORACLE_AGENT_ADDRESS,
            message=ProphecyRequest(question=request.question, personality=request.personality),
            timeout=30.0
        )
        
        if not response:
            raise HTTPException(status_code=504, detail="No response from Oracle Agent (Timeout)")

        # The response payload is bytes, so we decode it.
        decoded_response = ProphecyResponse.parse_raw(response.decode_payload())
        return decoded_response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {e}")

@app.post("/immortalize", response_model=StorageResponse)
async def immortalize_prophecy(request: APIStorageRequest):
    """Receives a completed prophecy and forwards it to the agent for storage."""
    try:
        response = await api_client.query(
            destination=ORACLE_AGENT_ADDRESS,
            message=StorageRequest(
                question=request.question,
                personality=request.personality,
                prophecy=request.prophecy,
                inputs=request.inputs
            ),
            timeout=45.0  # Give more time for filecoin upload
        )

        if not response:
            raise HTTPException(status_code=504, detail="No response from Oracle Agent for storage (Timeout)")
        
        decoded_response = StorageResponse.parse_raw(response.decode_payload())
        return decoded_response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred during storage: {e}")

# This block allows running the server directly for development
if __name__ == "__main__":
    if ORACLE_AGENT_ADDRESS == "agent1q...":
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print("!!! WARNING: ORACLE_AGENT_ADDRESS is not set in main.py       !!!")
        print("!!! You must run oracle_agent.py first and paste its address. !!!")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    
    uvicorn.run(app, host="0.0.0.0", port=8080)