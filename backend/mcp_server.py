"""
MongoDB MCP Server — Python implementation of Model Context Protocol for MongoDB.
Uses the official `mcp` Python SDK to expose MongoDB as MCP tools.
"""
import json
import asyncio
from typing import Any
from datetime import datetime

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
import pymongo
from pymongo import MongoClient
from bson import ObjectId, json_util


# ── MongoDB Connection ──

MONGO_URI = "mongodb://127.0.0.1:27017"
client: MongoClient = None


def get_client() -> MongoClient:
    global client
    if client is None:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return client


def get_db(database: str):
    return get_client()[database]


def serialize_docs(docs: list) -> str:
    """Convert MongoDB docs to JSON-serializable string."""
    return json.dumps(docs, indent=2, default=str, ensure_ascii=False)


# ── MCP Server ──

server = Server("mongodb-mcp-server")


# ── Tool Definitions ──

@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(name="list-databases", description="List all MongoDB databases", inputSchema={"type": "object", "properties": {}}),
        Tool(name="list-collections", description="List all collections in a database", inputSchema={"type": "object", "properties": {"database": {"type": "string"}}, "required": ["database"]}),
        Tool(name="collection-schema", description="Get schema information for a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}}, "required": ["database", "collection"]}),
        Tool(name="find", description="Find documents in a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "filter": {"type": "string", "description": "JSON filter string", "default": "{}"}, "limit": {"type": "integer", "default": 10}, "skip": {"type": "integer", "default": 0}, "sort": {"type": "string", "description": "JSON sort string", "default": "{}"}, "projection": {"type": "string", "description": "JSON projection string", "default": "{}"}}, "required": ["database", "collection"]}),
        Tool(name="aggregate", description="Run an aggregation pipeline", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "pipeline": {"type": "string", "description": "JSON array of pipeline stages"}}, "required": ["database", "collection", "pipeline"]}),
        Tool(name="count", description="Count documents matching a filter", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "filter": {"type": "string", "description": "JSON filter string", "default": "{}"}}, "required": ["database", "collection"]}),
        Tool(name="insert-many", description="Insert multiple documents into a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "documents": {"type": "string", "description": "JSON array of documents"}}, "required": ["database", "collection", "documents"]}),
        Tool(name="update-many", description="Update documents matching a filter", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "filter": {"type": "string"}, "update": {"type": "string", "description": "Update operations as JSON"}}, "required": ["database", "collection", "filter", "update"]}),
        Tool(name="delete-many", description="Delete documents matching a filter", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "filter": {"type": "string"}}, "required": ["database", "collection", "filter"]}),
        Tool(name="create-collection", description="Create a new collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}}, "required": ["database", "collection"]}),
        Tool(name="drop-collection", description="Drop a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}}, "required": ["database", "collection"]}),
        Tool(name="create-index", description="Create an index on a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "keys": {"type": "string", "description": "JSON object of field:direction pairs"}, "options": {"type": "string", "description": "JSON options object", "default": "{}"}}, "required": ["database", "collection", "keys"]}),
        Tool(name="db-stats", description="Get database statistics", inputSchema={"type": "object", "properties": {"database": {"type": "string"}}, "required": ["database"]}),
        Tool(name="explain", description="Explain a query execution plan", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}, "filter": {"type": "string"}}, "required": ["database", "collection", "filter"]}),
        Tool(name="collection-storage-size", description="Get collection storage size in bytes", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}}, "required": ["database", "collection"]}),
        Tool(name="collection-indexes", description="List indexes on a collection", inputSchema={"type": "object", "properties": {"database": {"type": "string"}, "collection": {"type": "string"}}, "required": ["database", "collection"]}),
    ]


# ── Tool Handlers ──

@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    try:
        result = await _handle_tool(name, arguments)
        return [TextContent(type="text", text=str(result))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def _handle_tool(name: str, args: dict[str, Any]) -> str:
    if name == "list-databases":
        dbs = get_client().list_database_names()
        return serialize_docs(dbs)

    elif name == "list-collections":
        db = get_db(args["database"])
        colls = db.list_collection_names()
        return serialize_docs(colls)

    elif name == "collection-schema":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        # Sample one document to infer schema
        doc = coll.find_one()
        if doc:
            schema = {k: type(v).__name__ for k, v in doc.items()}
            return serialize_docs({"collection": args["collection"], "sample_fields": schema, "sample_doc": doc})
        return serialize_docs({"collection": args["collection"], "sample_fields": {}, "note": "Collection is empty"})

    elif name == "find":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        filter_dict = json.loads(args.get("filter", "{}"))
        limit = args.get("limit", 10)
        skip = args.get("skip", 0)
        sort_dict = json.loads(args.get("sort", "{}")) if args.get("sort") else None
        projection = json.loads(args.get("projection", "{}")) if args.get("projection") else None

        cursor = coll.find(filter_dict, projection).skip(skip).limit(limit)
        if sort_dict:
            cursor = cursor.sort([(k, v) for k, v in sort_dict.items()])
        docs = list(cursor)
        return serialize_docs(docs)

    elif name == "aggregate":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        pipeline = json.loads(args["pipeline"])
        docs = list(coll.aggregate(pipeline))
        return serialize_docs(docs)

    elif name == "count":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        filter_dict = json.loads(args.get("filter", "{}"))
        count = coll.count_documents(filter_dict)
        return str(count)

    elif name == "insert-many":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        docs = json.loads(args["documents"])
        result = coll.insert_many(docs)
        return serialize_docs({"inserted_ids": [str(id) for id in result.inserted_ids], "count": len(result.inserted_ids)})

    elif name == "update-many":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        filter_dict = json.loads(args["filter"])
        update_dict = json.loads(args["update"])
        result = coll.update_many(filter_dict, update_dict)
        return serialize_docs({"matched": result.matched_count, "modified": result.modified_count})

    elif name == "delete-many":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        filter_dict = json.loads(args["filter"])
        result = coll.delete_many(filter_dict)
        return serialize_docs({"deleted": result.deleted_count})

    elif name == "create-collection":
        db = get_db(args["database"])
        db.create_collection(args["collection"])
        return serialize_docs({"created": args["collection"]})

    elif name == "drop-collection":
        db = get_db(args["database"])
        db[args["collection"]].drop()
        return serialize_docs({"dropped": args["collection"]})

    elif name == "create-index":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        keys = json.loads(args["keys"])
        options = json.loads(args.get("options", "{}")) if args.get("options") else {}
        result = coll.create_index([(k, v) for k, v in keys.items()], **options)
        return serialize_docs({"index": result})

    elif name == "db-stats":
        db = get_db(args["database"])
        stats = db.command("dbStats")
        return serialize_docs(stats)

    elif name == "explain":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        filter_dict = json.loads(args["filter"])
        plan = coll.find(filter_dict).explain()
        return serialize_docs({"executionStats": plan.get("executionStats", {})})

    elif name == "collection-storage-size":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        stats = db.command("collStats", args["collection"])
        return serialize_docs({"size_bytes": stats.get("size", 0), "count": stats.get("count", 0)})

    elif name == "collection-indexes":
        db = get_db(args["database"])
        coll = db[args["collection"]]
        indexes = list(coll.list_indexes())
        return serialize_docs(indexes)

    else:
        return f"Unknown tool: {name}"


# ── Entry Point ──

async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
