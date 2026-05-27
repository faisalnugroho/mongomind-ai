"""Configuration from environment variables."""
import os
from pathlib import Path
from dataclasses import dataclass
from dotenv import load_dotenv

# Load .env from project root (parent of backend/)
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class Config:
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    mongodb_uri: str = os.getenv("MONGODB_URI", "mongodb://127.0.0.1:27017")
    mcp_port: int = int(os.getenv("MCP_SERVER_PORT", "3000"))


_config: Config | None = None


def get_config() -> Config:
    return Config()
