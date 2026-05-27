"""
MongoDB MCP Client — communicates with mongodb-mcp-server over HTTP.
"""
import json
import httpx
from typing import Any


class MongoDBMCPClient:
    """HTTP client for MongoDB MCP Server."""

    def __init__(self, base_url: str = "http://127.0.0.1:3000"):
        self.base_url = base_url
        self._next_id = 1

    async def _call_tool(self, tool_name: str, arguments: dict[str, Any] = None) -> dict:
        """Call an MCP tool via JSON-RPC over HTTP."""
        request_id = self._next_id
        self._next_id += 1

        payload = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments or {},
            },
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(self.base_url, json=payload)
            response.raise_for_status()
            return response.json()

    # ── Database tools ──

    async def list_databases(self) -> list[str]:
        result = await self._call_tool("list-databases")
        return result.get("result", {}).get("content", [])

    async def list_collections(self, database: str) -> list[str]:
        result = await self._call_tool("list-collections", {"database": database})
        content = result.get("result", {}).get("content", [])
        return [c.get("text", "") for c in content] if content else []

    async def collection_schema(self, database: str, collection: str) -> dict:
        result = await self._call_tool("collection-schema", {
            "database": database,
            "collection": collection,
        })
        return result.get("result", {})

    async def find(
        self, database: str, collection: str, filter: dict = None,
        limit: int = 10, skip: int = 0, sort: dict = None,
        projection: dict = None
    ) -> list[dict]:
        args = {"database": database, "collection": collection, "limit": limit, "skip": skip}
        if filter:
            args["filter"] = filter
        if sort:
            args["sort"] = sort
        if projection:
            args["projection"] = projection
        result = await self._call_tool("find", args)
        content = result.get("result", {}).get("content", [])
        return content

    async def aggregate(self, database: str, collection: str, pipeline: list[dict]) -> list[dict]:
        result = await self._call_tool("aggregate", {
            "database": database,
            "collection": collection,
            "pipeline": pipeline,
        })
        content = result.get("result", {}).get("content", [])
        return content

    async def count(self, database: str, collection: str, filter: dict = None) -> int:
        args = {"database": database, "collection": collection}
        if filter:
            args["filter"] = filter
        result = await self._call_tool("count", args)
        content = result.get("result", {}).get("content", [])
        return int(content[0].get("text", "0")) if content else 0

    async def insert_many(self, database: str, collection: str, documents: list[dict]) -> dict:
        result = await self._call_tool("insert-many", {
            "database": database,
            "collection": collection,
            "documents": documents,
        })
        return result.get("result", {})

    async def update_many(self, database: str, collection: str, filter: dict, update: dict) -> dict:
        result = await self._call_tool("update-many", {
            "database": database,
            "collection": collection,
            "filter": filter,
            "update": update,
        })
        return result.get("result", {})

    async def delete_many(self, database: str, collection: str, filter: dict) -> dict:
        result = await self._call_tool("delete-many", {
            "database": database,
            "collection": collection,
            "filter": filter,
        })
        return result.get("result", {})

    async def create_collection(self, database: str, collection: str) -> dict:
        result = await self._call_tool("create-collection", {
            "database": database,
            "collection": collection,
        })
        return result.get("result", {})

    async def drop_collection(self, database: str, collection: str) -> dict:
        result = await self._call_tool("drop-collection", {
            "database": database,
            "collection": collection,
        })
        return result.get("result", {})

    async def create_index(self, database: str, collection: str, keys: dict, options: dict = None) -> dict:
        args = {"database": database, "collection": collection, "keys": keys}
        if options:
            args["options"] = options
        result = await self._call_tool("create-index", args)
        return result.get("result", {})

    async def db_stats(self, database: str) -> dict:
        result = await self._call_tool("db-stats", {"database": database})
        return result.get("result", {})

    async def explain(self, database: str, collection: str, filter: dict) -> dict:
        result = await self._call_tool("explain", {
            "database": database,
            "collection": collection,
            "filter": filter,
        })
        return result.get("result", {})

    async def collection_storage_size(self, database: str, collection: str) -> int:
        result = await self._call_tool("collection-storage-size", {
            "database": database,
            "collection": collection,
        })
        content = result.get("result", {}).get("content", [])
        return int(content[0].get("text", "0")) if content else 0

    async def check_connection(self) -> bool:
        """Verify MCP server is reachable."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health", timeout=5.0)
                return response.status_code == 200
        except Exception:
            return False
