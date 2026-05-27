"""
MongoMind — Natural Language MongoDB Agent
FastAPI backend serving the agent and frontend.
"""
import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from contextlib import asynccontextmanager
from pymongo import MongoClient

from .agent import run_agent
from .config import get_config

config = get_config()
mongo_client = MongoClient(config.mongodb_uri, serverSelectionTimeoutMS=5000)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Verify MongoDB connection on startup."""
    print(f"🔍 Checking MongoDB at {config.mongodb_uri}...")
    try:
        mongo_client.admin.command("ping")
        dbs = mongo_client.list_database_names()
        print(f"✅ MongoDB connected! Databases: {', '.join(dbs[:5])}")
        print(f"🧠 Gemini model: gemini-2.5-flash")
    except Exception as e:
        print(f"⚠️  MongoDB connection failed: {e}")
    yield


app = FastAPI(
    title="MongoMind",
    description="AI Agent for MongoDB — powered by Google Gemini 2.5 Flash + MCP",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/", response_class=HTMLResponse)
async def root():
    with open("frontend/index.html") as f:
        return f.read()


@app.get("/api/health")
async def health():
    try:
        mongo_client.admin.command("ping")
        mongo_ok = True
        dbs = mongo_client.list_database_names()
    except Exception:
        mongo_ok = False
        dbs = []

    return {
        "status": "ok",
        "mongodb": "connected" if mongo_ok else "disconnected",
        "databases": dbs[:5],
        "model": "gemini-2.5-flash",
    }


@app.get("/api/databases")
async def list_databases():
    try:
        dbs = mongo_client.list_database_names()
        return {"databases": dbs}
    except Exception as e:
        return {"error": str(e)}


@app.get("/api/collections")
async def list_collections(database: str):
    try:
        db = mongo_client[database]
        colls = db.list_collection_names()
        return {"database": database, "collections": colls}
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/query")
async def query(request: dict):
    """Process a natural language query through the agent."""
    message = request.get("message", "")
    if not message:
        return {"error": "No message provided"}

    try:
        result = await run_agent(message)
        return result
    except Exception as e:
        return {"error": str(e), "answer": f"I encountered an error: {str(e)}"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time agent interaction."""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)
            message = request.get("message", "")
            if not message:
                await websocket.send_json({"error": "No message"})
                continue
            try:
                result = await run_agent(message)
                await websocket.send_json(result)
            except Exception as e:
                await websocket.send_json({"error": str(e)})
    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
