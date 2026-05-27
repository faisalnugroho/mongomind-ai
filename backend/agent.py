"""
MongoMind Agent — LangGraph agent with Gemini 2.5 Flash + MongoDB tools.
Uses pymongo directly for performance; MCP server available as standalone.
"""
import json
from typing import Any, TypedDict
from datetime import datetime

from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from .gemini_model import GeminiChatModel
from .config import get_config

config = get_config()
client = MongoClient(config.mongodb_uri, serverSelectionTimeoutMS=5000)


# ── Agent State ──

class AgentState(TypedDict):
    messages: list
    context: dict


# ── System Prompt ──

SYSTEM_PROMPT = """You are MongoMind, an AI agent powered by Google Gemini 2.5 Flash that connects to MongoDB via the Model Context Protocol (MCP).

You have direct access to a MongoDB database. Your job is to:
1. Understand the user's request in natural language
2. Translate it into the appropriate MongoDB operations
3. Execute them and return clear, insightful results

Available operations:
- list_databases, list_collections, collection_schema
- find_documents (with filter, sort, limit, skip, projection)
- aggregate_documents (full aggregation pipeline)
- count_documents
- insert_documents, update_documents, delete_documents
- create_collection, drop_collection, create_index
- db_stats, explain_query, collection_storage_size, collection_indexes

Guidelines:
- Always explore available databases/collections first if user doesn't specify
- Use aggregate() for complex analysis (grouping, sorting, computing stats)
- Use explain() to check query performance when relevant
- Present results in a human-friendly way
- Limit results to a reasonable number (10-20 docs max unless asked)
- Suggest optimizations when you spot slow query patterns
- Use markdown formatting for readable output

Current date: """ + datetime.now().strftime("%B %d, %Y") + """

Respond helpfully and concisely. Always perform the action — don't just describe it."""


# ── MongoDB Tools ──

@tool
async def list_databases() -> str:
    """List all MongoDB databases."""
    try:
        dbs = client.list_database_names()
        return json.dumps(dbs, indent=2, default=str)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def list_collections(database: str) -> str:
    """List all collections in a specific database."""
    try:
        db = client[database]
        colls = db.list_collection_names()
        return json.dumps({"database": database, "collections": colls}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def collection_schema(database: str, collection: str) -> str:
    """Get schema info for a collection (field names, types, sample document)."""
    try:
        db = client[database]
        coll = db[collection]
        doc = coll.find_one()
        if doc:
            schema = {k: type(v).__name__ for k, v in doc.items()}
            return json.dumps({
                "collection": collection,
                "document_count": coll.count_documents({}),
                "fields": schema,
                "sample": str(doc)[:500]
            }, indent=2, default=str)
        return json.dumps({"collection": collection, "note": "Collection is empty"}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def find_documents(
    database: str, collection: str,
    filter: str = "{}", limit: int = 10, skip: int = 0,
    sort: str = "{}", projection: str = "{}"
) -> str:
    """Find documents in a collection. All JSON params are strings."""
    try:
        db = client[database]
        coll = db[collection]
        filter_dict = json.loads(filter) if filter else {}
        sort_dict = json.loads(sort) if sort else None
        proj_dict = json.loads(projection) if projection else None

        cursor = coll.find(filter_dict, proj_dict).skip(skip).limit(limit)
        if sort_dict:
            cursor = cursor.sort(list(sort_dict.items()))

        docs = list(cursor)
        total = coll.count_documents(filter_dict)
        return json.dumps({
            "count": len(docs),
            "total_matching": total,
            "documents": json.loads(json.dumps(docs, default=str))
        }, indent=2, default=str)
    except PyMongoError as e:
        return f"Database error: {e}"
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"


@tool
async def aggregate_documents(database: str, collection: str, pipeline: str) -> str:
    """Run an aggregation pipeline. pipeline is a JSON array string."""
    try:
        db = client[database]
        coll = db[collection]
        pipe = json.loads(pipeline)
        results = list(coll.aggregate(pipe))
        return json.dumps({"count": len(results), "results": json.loads(json.dumps(results, default=str))}, indent=2, default=str)
    except PyMongoError as e:
        return f"Database error: {e}"
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"


@tool
async def count_documents(database: str, collection: str, filter: str = "{}") -> str:
    """Count documents matching a JSON filter."""
    try:
        db = client[database]
        coll = db[collection]
        filter_dict = json.loads(filter) if filter else {}
        count = coll.count_documents(filter_dict)
        return json.dumps({"count": count, "filter": str(filter_dict)}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def db_stats(database: str) -> str:
    """Get database statistics (size, collections, indexes)."""
    try:
        db = client[database]
        stats = db.command("dbStats")
        clean = {
            "db": stats.get("db"),
            "collections": stats.get("collections"),
            "documents": stats.get("objects"),
            "data_size_mb": round(stats.get("dataSize", 0) / (1024 * 1024), 2),
            "index_size_mb": round(stats.get("indexSize", 0) / (1024 * 1024), 2),
            "total_size_mb": round(stats.get("storageSize", 0) / (1024 * 1024), 2),
        }
        return json.dumps(clean, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def explain_query(database: str, collection: str, filter: str) -> str:
    """Explain a query's execution plan (for optimization)."""
    try:
        db = client[database]
        coll = db[collection]
        filter_dict = json.loads(filter)
        plan = coll.find(filter_dict).explain()
        exec_stats = plan.get("executionStats", {})
        clean = {
            "execution_time_ms": exec_stats.get("executionTimeMillis"),
            "total_docs_examined": exec_stats.get("totalDocsExamined"),
            "total_docs_returned": exec_stats.get("nReturned"),
            "index_used": exec_stats.get("indexName", "COLLSCAN (no index — consider adding one!)"),
            "stage": exec_stats.get("executionStages", {}).get("stage", "unknown"),
        }
        return json.dumps(clean, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def insert_documents(database: str, collection: str, documents: str) -> str:
    """Insert documents. documents is a JSON array string."""
    try:
        db = client[database]
        coll = db[collection]
        docs = json.loads(documents)
        if not isinstance(docs, list):
            docs = [docs]
        result = coll.insert_many(docs)
        return json.dumps({"inserted": len(result.inserted_ids)}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {e}"


@tool
async def update_documents(database: str, collection: str, filter: str, update: str) -> str:
    """Update documents matching a filter. Both are JSON strings."""
    try:
        db = client[database]
        coll = db[collection]
        filter_dict = json.loads(filter)
        update_dict = json.loads(update)
        result = coll.update_many(filter_dict, update_dict)
        return json.dumps({"matched": result.matched_count, "modified": result.modified_count}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def delete_documents(database: str, collection: str, filter: str) -> str:
    """Delete documents matching a JSON filter."""
    try:
        db = client[database]
        coll = db[collection]
        filter_dict = json.loads(filter)
        result = coll.delete_many(filter_dict)
        return json.dumps({"deleted": result.deleted_count}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def create_collection(database: str, collection: str) -> str:
    """Create a new collection in a database."""
    try:
        db = client[database]
        db.create_collection(collection)
        return json.dumps({"created": f"{database}.{collection}"}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def drop_collection(database: str, collection: str) -> str:
    """Drop (delete) a collection entirely."""
    try:
        db = client[database]
        db[collection].drop()
        return json.dumps({"dropped": f"{database}.{collection}"}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def create_index(database: str, collection: str, keys: str, options: str = "{}") -> str:
    """Create an index. keys: '{"field": 1}' for ascending, '{"field": -1}' for descending."""
    try:
        db = client[database]
        coll = db[collection]
        keys_dict = json.loads(keys)
        opts_dict = json.loads(options) if options else {}
        result = coll.create_index(list(keys_dict.items()), **opts_dict)
        return json.dumps({"index": result, "collection": f"{database}.{collection}"}, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def collection_storage_size(database: str, collection: str) -> str:
    """Get the storage size of a collection in bytes."""
    try:
        db = client[database]
        stats = db.command("collStats", collection)
        return json.dumps({
            "collection": collection,
            "size_mb": round(stats.get("size", 0) / (1024 * 1024), 2),
            "document_count": stats.get("count", 0),
            "avg_doc_size_bytes": stats.get("avgObjSize", 0),
        }, indent=2)
    except PyMongoError as e:
        return f"Database error: {e}"


@tool
async def collection_indexes(database: str, collection: str) -> str:
    """List all indexes on a collection."""
    try:
        db = client[database]
        coll = db[collection]
        indexes = list(coll.list_indexes())
        clean = [{k: v for k, v in idx.items() if k != 'v'} for idx in indexes]
        return json.dumps(clean, indent=2, default=str)
    except PyMongoError as e:
        return f"Database error: {e}"


# ── Tool Registry ──

TOOLS = [
    list_databases, list_collections, collection_schema,
    find_documents, aggregate_documents, count_documents,
    db_stats, explain_query, collection_storage_size, collection_indexes,
    insert_documents, update_documents, delete_documents,
    create_collection, drop_collection, create_index,
]

TOOLS_BY_NAME = {t.name: t for t in TOOLS}


# ── Build Agent Graph ──

llm = GeminiChatModel(
    model_name="gemini-2.5-flash",
    api_key=config.gemini_api_key,
    temperature=0.2,
    max_output_tokens=2048,
)

llm_with_tools = llm.bind_tools(TOOLS)


async def agent_node(state: AgentState) -> AgentState:
    """Agent reasoning node."""
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages

    response = await llm_with_tools.ainvoke(messages)
    return {"messages": [response], "context": state.get("context", {})}


async def router(state: AgentState) -> str:
    """Route to tools or end."""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    return "end"


workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", ToolNode(TOOLS))
workflow.set_entry_point("agent")
workflow.add_conditional_edges("agent", router, {"tools": "tools", "end": END})
workflow.add_edge("tools", "agent")

agent_graph = workflow.compile()


# ── Public API ──

async def run_agent(user_message: str) -> dict[str, Any]:
    """Run the agent and return structured results."""
    initial_state: AgentState = {
        "messages": [HumanMessage(content=user_message)],
        "context": {},
    }

    steps = []
    final_answer = ""
    tool_calls_made = []

    async for event in agent_graph.astream(initial_state, stream_mode="values"):
        if "messages" not in event:
            continue
        for msg in event["messages"]:
            if isinstance(msg, AIMessage):
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_calls_made.append({"tool": tc["name"], "args": tc["args"]})
                if msg.content and not (hasattr(msg, "tool_calls") and msg.tool_calls):
                    final_answer += msg.content
            elif isinstance(msg, ToolMessage):
                steps.append({"tool": msg.name, "result": msg.content[:2000]})

    return {
        "answer": final_answer.strip() or "(No text response — see tool results)",
        "steps": steps,
        "tool_calls": tool_calls_made,
    }
