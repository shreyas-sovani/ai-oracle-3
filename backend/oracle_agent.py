import os
import json
import logging
import httpx
from openai import OpenAI
from dotenv import load_dotenv
from uagents import Agent, Model, Context, Protocol

# --- Setup ---
# Load environment variables from .env file
load_dotenv()

# Configure basic logging
logging.basicConfig(level=logging.INFO)

# Get API keys from environment
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
LIGHTHOUSE_API_KEY = os.getenv("LIGHTHOUSE_API_KEY")
ORACLE_SEED = os.getenv("ORACLE_SEED")

# Check if keys are available
if not all([OPENAI_API_KEY, LIGHTHOUSE_API_KEY, ORACLE_SEED]):
    raise ValueError("One or more essential environment variables are missing!")

# Initialize OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)


# --- Data Models for Agent Communication ---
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


# --- Helper Functions (Core Logic) ---
def get_pyth_data() -> dict:
    """Fetches real-time asset prices from Pyth Network."""
    # Price feeds for major cryptocurrencies (you can find more IDs on Pyth's website)
    price_ids = [
        "0xe62df6c8b4a85fe1a67db44dc12de5db330f7ac66b72dc658afedf0f4a415b43",  # BTC/USD
        "0xff61491a931112ddf1bd8147cd1b641375f79f5825126d665480874634fd0ace",  # ETH/USD
        "0xca80ba6dc32e08d06f1aa886011bf1175c75be92",  # SOL/USD
    ]
    # Pythnet Hermes endpoint
    url = "https://hermes.pyth.network/v2/updates/price/latest"
    params = {"ids[]": price_ids, "encoding": "json"}

    try:
        response = httpx.get(url, params=params, timeout=10.0)
        response.raise_for_status()  # Raise an exception for bad status codes
        data = response.json()
        
        parsed_prices = {}
        for price_update in data.get("parsed", []):
            symbol = f"{price_update['price']['price_feed_id']}" # Using ID for uniqueness
            price = int(price_update['price']['price']) * (10 ** price_update['price']['expo'])
            parsed_prices[symbol] = f"${price:,.2f}"
            
        logging.info(f"Successfully fetched Pyth data: {parsed_prices}")
        return parsed_prices
    except httpx.RequestError as exc:
        logging.error(f"Error fetching Pyth data: {exc}")
        return {"error": str(exc)}

def generate_llm_prophecy(question: str, personality: str, pyth_data: dict) -> str:
    """Generates a cryptic prophecy using OpenAI's LLM."""
    prompt = f"""
    You are the AI Oracle of Oddities.
    A user has asked the following question: "{question}"
    
    You must answer in the persona of: "{personality}".
    
    To aid your prophecy, consider these real-time, chaotic data points from the blockchain (Pyth Network prices):
    {json.dumps(pyth_data, indent=2)}

    Now, deliver a short, cryptic, and poetic prophecy in response to the user's question.
    Do not explain the data. Weave the numbers and symbols subtly into the prophecy.
    The prophecy must be enigmatic and no more than 3-4 sentences long.
    """
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=150
        )
        prophecy = response.choices[0].message.content.strip()
        logging.info("Successfully generated prophecy.")
        return prophecy
    except Exception as exc:
        logging.error(f"Error generating LLM prophecy: {exc}")
        return "The digital ether crackles with interference... the vision is unclear."

def store_on_filecoin(payload: dict) -> str:
    """Uploads a JSON object to Filecoin via Lighthouse.storage and returns the CID."""
    url = "https://node.lighthouse.storage/api/v2/json/upload"
    headers = {'Authorization': f'Bearer {LIGHTHOUSE_API_KEY}'}
    data = {"file": (f"{payload['inputs']['tx_hash'][:10]}.json", json.dumps(payload))}

    try:
        # Using requests for multipart file upload as it's simpler
        import requests
        response = requests.post(url, files=data, headers=headers)
        response.raise_for_status()
        
        result = response.json()
        cid = result.get("Hash")
        logging.info(f"Successfully stored data on Filecoin. CID: {cid}")
        return cid
    except requests.RequestError as exc:
        logging.error(f"Error storing on Filecoin: {exc}")
        return None


# --- Agent Definition ---
oracle = Agent(
    name="oracle_agent",
    seed=ORACLE_SEED,
)

# A protocol to structure the conversation
oracle_proto = Protocol("OracleProtocol")

@oracle_proto.on_message(model=ProphecyRequest, replies=ProphecyResponse)
async def handle_prophecy_request(ctx: Context, sender: str, msg: ProphecyRequest):
    ctx.logger.info(f"Received prophecy request from {sender}: {msg.question}")
    
    # 1. Fetch data from Pyth
    pyth_data = get_pyth_data()
    
    # 2. Generate prophecy from LLM
    prophecy = generate_llm_prophecy(msg.question, msg.personality, pyth_data)
    
    # 3. Send response back
    await ctx.send(sender, ProphecyResponse(prophecy=prophecy, inputs={"pyth_data": pyth_data}))

@oracle_proto.on_message(model=StorageRequest, replies=StorageResponse)
async def handle_storage_request(ctx: Context, sender: str, msg: StorageRequest):
    ctx.logger.info(f"Received storage request from {sender}")
    
    # Create a structured payload for storage
    storage_payload = {
        "question": msg.question,
        "personality": msg.personality,
        "prophecy": msg.prophecy,
        "inputs": msg.inputs,
        # Add a mock transaction hash for context
        "inputs": {**msg.inputs, "tx_hash": os.urandom(32).hex()}
    }
    
    # 1. Store data on Filecoin
    cid = store_on_filecoin(storage_payload)
    
    # 2. Send confirmation response
    success = bool(cid)
    await ctx.send(sender, StorageResponse(cid=cid, success=success))

# Publish the protocol
oracle.include(oracle_proto)

if __name__ == "__main__":
    logging.info(f"Oracle Agent starting...")
    logging.info(f"Agent address: {oracle.address}")
    oracle.run()