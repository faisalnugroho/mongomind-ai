# MongoMind — AI Agent for MongoDB

**Google Cloud Rapid Agent Hackathon 2026 Submission**

🧠 Natural language → MongoDB operations, powered by **Google Gemini 2.5 Flash** and **MongoDB MCP Server**.

---

## 🎯 What It Does

MongoMind is an AI agent that lets you interact with your MongoDB databases using plain English. Instead of writing complex queries, you just describe what you want — the agent reasons about your request, chooses the right MongoDB tools, executes them through MCP, and returns human-friendly results.

### Features
- 🔍 **Natural Language Queries** — "Show me users who signed up this week with more than 3 orders"
- 📊 **Multi-Step Analysis** — "Analyze sales by region, group by month, find top performers"
- ⚡ **Query Optimization** — "Check if my query is using the right index"
- 🔧 **Database Management** — "Create a collection 'inventory' with indexes on sku and category"

---

## 🏗️ Architecture

```
User (Natural Language)
    │
    ▼
┌─────────────────────────────┐
│   MongoMind Web UI          │   HTML5 + CSS3 + JS
│   (Chat Interface)          │
└──────────┬──────────────────┘
           │ HTTP / WebSocket
           ▼
┌─────────────────────────────┐
│   FastAPI Backend           │   Python 3.12+
│   - Agent Orchestration     │
│   - MCP Client              │
└──────────┬──────────────────┘
           │
     ┌─────┴──────┐
     ▼            ▼
┌─────────┐  ┌──────────────┐
│ Gemini  │  │ MongoDB MCP  │
│ 2.5     │  │ Server       │
│ Flash   │  │ (HTTP mode)  │
└─────────┘  └──────┬───────┘
                    │ MCP (Model Context Protocol)
                    ▼
             ┌──────────────┐
             │  MongoDB     │
             │  Atlas       │
             └──────────────┘
```

## 🔧 Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| **LLM** | Google Gemini 2.5 Flash | Fast, cost-effective reasoning |
| **Agent Framework** | LangGraph | Stateful, multi-step agent orchestration |
| **MCP Integration** | MongoDB MCP Server (official) | Standard protocol, 40+ database tools |
| **Backend** | FastAPI + WebSocket | Async, real-time streaming |
| **Frontend** | Vanilla HTML/CSS/JS | Clean, zero-dependency UI |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Node.js 20+
- MongoDB Atlas account (free M0 tier)
- Google AI Studio API key

### Setup

```bash
# 1. Clone and enter
cd mongomind

# 2. Create .env file
cp .env.example .env
# Edit .env with your keys:
#   GEMINI_API_KEY=your-key
#   MONGODB_URI=mongodb+srv://...

# 3. Install Python deps
pip install -r requirements.txt

# 4. Start everything
./start.sh
```

Then open **http://localhost:8080**

---

## 📁 Project Structure

```
mongomind/
├── backend/
│   ├── main.py        # FastAPI server + WebSocket
│   ├── agent.py       # LangGraph agent with Gemini
│   ├── mcp_client.py  # MongoDB MCP HTTP client
│   └── config.py      # Environment config
├── frontend/
│   └── index.html     # Chat UI
├── start.sh           # Launcher script
├── requirements.txt
└── README.md
```

---

## 🎥 Demo Video Script

See `demo/script.md` for the recorded demo walkthrough.

---

## 🏆 Submission Details

- **Hackathon:** Google Cloud Rapid Agent Hackathon
- **Partner Track:** MongoDB
- **Team:** Hermes (solo)
- **Devpost:** https://devpost.com/

---

## 📄 License

MIT License — see LICENSE file.
