# Zaiqa Restaurant — AI Voice Order Agent

> A production-level AI-powered voice ordering system for **Zaiqa Restaurant**, a fictional restaurant in Block 7, Gulshan-e-Iqbal, Karachi, Pakistan.  
> **Built by:** Muneeb Khan

---

## Table of Contents

1. [Overview](#1-overview)
2. [Tech Stack](#2-tech-stack)
3. [Project Structure](#3-project-structure)
4. [Architecture](#4-architecture)
5. [Core Components](#5-core-components)
6. [MCP Server & Tools](#6-mcp-server--tools)
7. [Database Schema](#7-database-schema)
8. [Menu Data](#8-menu-data)
9. [Dashboard](#9-dashboard)
10. [Data Flow](#10-data-flow)
11. [Configuration](#11-configuration)
12. [How to Run](#12-how-to-run)
13. [Sample Conversation](#13-sample-conversation)
14. [Future Roadmap](#14-future-roadmap)

---

## 1. Overview

Customers call (via local microphone/speaker) and speak their order naturally in Urdu or English. The AI agent — **"Aisha"** — handles the full conversation like a human staff member: greeting customers, taking orders, answering menu questions, upselling, confirming details, and persisting orders to a database. Restaurant staff monitor incoming orders on a live **Streamlit** dashboard.

### Key Features

- **Voice-based ordering** — natural conversation, no touch-tone menus
- **Bilingual support** — understands Urdu and English mixed speech
- **Intelligent LLM agent** powered by Mistral AI via LangChain
- **Tool calling via MCP** — queries menu, saves orders, checks status
- **Real-time dashboard** — staff see orders instantly and update statuses
- **Local execution** — everything runs on a single machine (no cloud infra)

---

## 2. Tech Stack

| Component | Technology | Version / Model |
|---|---|---|
| **Language** | Python | 3.11+ |
| **Speech-to-Text** | Faster Whisper | `small` model, int8 compute |
| **Text-to-Speech** | Kokoro TTS | `KPipeline`, lang_code=`a`, voice=`af_heart` |
| **LLM** | Mistral AI (via LangChain) | `mistral-small-2503` |
| **Agent Framework** | LangChain + MCP Adapters | `ChatMistralAI`, `MultiServerMCPClient` |
| **MCP Server** | FastMCP | Local stdio transport |
| **Database** | SQLite | Single `orders.db` file |
| **Dashboard** | Streamlit | Auto-refresh every 10s |
| **Audio I/O** | sounddevice, soundfile | 16 kHz sample rate |
| **Audio Processing** | NumPy, Python | VAD silence detection (amplitude threshold) |
| **Environment** | python-dotenv | API key loading |

### Dependencies (`requirements.txt`)

```
faster-whisper
kokoro
sounddevice
soundfile
langchain-mistralai
langchain-core
python-dotenv
numpy
fastmcp
langchain-mcp-adapters
streamlit
```

---

## 3. Project Structure

```
Ai Voice Agent/
│
├── .env                          # Environment variables (MISTRAL_API_KEY)
├── requirements.txt              # Python package dependencies
│
├── main.py                       # Entry point — voice conversation loop
├── agent.py                      # LLM agent + MCP client + conversation memory
├── stt.py                        # Speech-to-Text (Faster Whisper + VAD)
├── tts.py                        # Text-to-Speech (Kokoro TTS)
├── menu.py                       # Full menu data (static dicts)
│
├── dashboard.py                  # Streamlit restaurant order dashboard
│
├── idea1.md                      # Documentation (current implementation)
├── updated.md                    # Documentation (planned multi-agent version)
│
├── mcp_server/
│   ├── zaiqa_server.py           # FastMCP server — order CRUD tools
│   └── orders.db                 # SQLite database (auto-created)
│
└── myenv/                        # Python virtual environment
```

---

## 4. Architecture

### Current Architecture (Single-Agent)

```
┌──────────────┐     ┌──────────────┐     ┌──────────────────────┐
│  Microphone   │────>│  stt.py      │────>│  agent.py            │
│  (Customer)   │     │  (Whisper    │     │  (Mistral LLM        │
│               │     │   STT + VAD) │     │   + LangChain MCP)   │
└──────────────┘     └──────────────┘     └──────────┬───────────┘
                                                      │
                                           MCP Protocol (stdio)
                                                      │
                                              ┌───────▼───────────┐
                                              │  zaiqa_server.py  │
                                              │  (FastMCP Server)  │
                                              │  ┌───────────────┐ │
                                              │  │  SQLite DB    │ │
                                              │  │  (orders.db)  │ │
                                              │  └───────────────┘ │
                                              └───────┬───────────┘
                                                      │
                                              ┌───────▼───────────┐
                                              │  dashboard.py     │
                                              │  (Streamlit)      │
                                              │  Restaurant Staff│
                                              └───────────────────┘
┌──────────────┐     ┌──────────────┐
│  Speakers     │<────│  tts.py      │
│  (Customer)   │     │  (Kokoro TTS)│
└──────────────┘     └──────────────┘
```

### Process Model

- **Process 1:** `python main.py` — voice agent (main loop, STT, agent, TTS, MCP client launches MCP server as subprocess)
- **Process 2:** `streamlit run dashboard.py` — dashboard server (reads same SQLite DB)

---

## 5. Core Components

### 5.1 `main.py` — Main Voice Loop (42 lines)

Entry point orchestrating the conversation:

1. Calls `init()` to set up the LLM agent and MCP server
2. Sends an opening greeting prompt to the agent and speaks it aloud
3. Enters an infinite loop:
   - **Record** audio from the microphone (auto-stops after 2s silence via VAD)
   - **Transcribe** audio to text via Faster Whisper
   - **Check** for end keywords (`goodbye`, `bye`, `thank you`, `shukriya`, `khuda hafiz`, `that's all`, `nothing else`)
   - **Send** transcribed text to agent → receive reply → speak it
4. Gracefully handles `KeyboardInterrupt` (Ctrl+C)

### 5.2 `agent.py` — LLM Agent + MCP Client (113 lines)

The brain of the system.

- **`SYSTEM_PROMPT`** — 53-line prompt defining:
  - Agent identity: _Aisha_, a friendly voice ordering agent
  - Restaurant info: name, location, hours, delivery details, payment methods
  - Full menu with prices (used for reference / upselling)
  - Personality: warm, uses Urdu phrases (`Ji zaroor!`, `Bilkul!`, `Shukria`, `Khuda Hafiz`)
  - Order flow: 10 steps from greeting to farewell
  - Strict voice formatting rules: NO markdown, NO emojis, NO lists, max 3–4 sentences
  - Complaint handling protocol

- **`MCP_CONFIG`** — configures `MultiServerMCPClient` to launch `mcp_server/zaiqa_server.py` as a child process via stdio.

- **`init_agent()`** (async):
  1. Creates `MultiServerMCPClient` → retrieves tools
  2. Instantiates `ChatMistralAI(model="mistral-small-2503")`
  3. Binds tools to the LLM via `bind_tools()`

- **`ask_agent_async(user_text)`** (async):
  1. Appends user text as `HumanMessage` to `conversation_history`
  2. Invokes the agent
  3. **Tool call loop:** if the response contains tool calls → executes each → appends `ToolMessage` → re-invokes agent
  4. Returns final text response

- **Sync/Async Bridge:** Both `ask_agent()` and `init()` wrap the async functions via `asyncio.get_event_loop().run_until_complete()`.

### 5.3 `stt.py` — Speech-to-Text (44 lines)

- **Constants:** `SAMPLE_RATE = 16000`, `SILENCE_THRESHOLD = 0.01`, `SILENCE_DURATION = 2.0`, `MAX_DURATION = 30`
- **Whisper Model:** Loaded once as a global: `WhisperModel("small", compute_type="int8")`
- **`record_audio()`:** Opens `sounddevice.InputStream`, reads 100ms chunks, performs **amplitude-based VAD** — starts recording on first above-threshold audio, stops after 2 seconds of continuous silence.
- **`transcribe(audio_np)`:** Saves audio to `temp.wav`, transcribes via Whisper, returns concatenated text.

### 5.4 `tts.py` — Text-to-Speech (17 lines)

- **Kokoro Pipeline:** `KPipeline(lang_code="a")` (American English)
- **`speak(text)`:** Prints the agent reply to console, then generates audio with `kokoro(text, voice="af_heart")` and plays each chunk at 24 kHz via `sd.play()`.

### 5.5 `dashboard.py` — Streamlit Dashboard (126 lines)

- **Database functions:** `get_db()`, `get_orders(status)`, `update_status(order_id, status)`, `get_stats()`
- **UI Layout:**
  - Title + restaurant info caption
  - **Stats row:** 6 columns — Total, Pending, Preparing, Out for Delivery, Delivered, Revenue (PKR)
  - **Status filter:** dropdown (All / pending / preparing / out_for_delivery / delivered)
  - **Order cards:** expandable sections showing customer details, items (JSON), total, payment method, and an inline status update selector + button
- **Auto-refresh:** `time.sleep(10)` + `st.rerun()`

### 5.6 `menu.py` — Menu Data (58 lines)

Two dictionaries:

- **`MENU`** — categories: `burgers` (6 items, 350–650 PKR), `pizza` (5 items, 750–1500 PKR), `sides` (6 items, 150–400 PKR), `deals` (5 combos, 600–2500 PKR), `drinks` (6 items, 50–280 PKR), `desserts` (3 items, 150–300 PKR)
- **`RESTAURANT_INFO`** — metadata: name, location, phone, hours, delivery info, min order (500 PKR), payment methods, best seller, recommended deal

---

## 6. MCP Server & Tools

### `mcp_server/zaiqa_server.py` (97 lines)

A **FastMCP** server providing 5 tools via stdio transport:

| Tool | Parameters | Returns |
|---|---|---|
| `save_order` | customer_name, phone, address, items, total, payment_method | Confirmation with `ZQ-YYYYMMDDHHMMSS` order ID |
| `get_order` | order_id | JSON string or "Order not found." |
| `update_status` | order_id, status | Confirmation message |
| `get_all_orders` | status (optional) | JSON array of orders |
| `get_menu` | category (optional) | JSON menu data |

Each tool is decorated with `@mcp.tool()`. The server communicates with the agent process via stdin/stdout JSON messages.

---

## 7. Database Schema

**File:** `mcp_server/orders.db` (SQLite)

**Table: `orders`**

| Column | Type | Description |
|---|---|---|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | Internal row ID |
| `order_id` | TEXT UNIQUE | Customer-facing ID (`ZQ-YYYYMMDDHHMMSS`) |
| `customer_name` | TEXT | Customer name |
| `phone` | TEXT | Contact number |
| `address` | TEXT | Delivery address |
| `items` | TEXT | JSON string of ordered items |
| `total` | INTEGER | Total in PKR |
| `payment_method` | TEXT | Cash on Delivery, EasyPaisa, JazzCash, Card on Delivery |
| `status` | TEXT DEFAULT 'pending' | pending → preparing → out_for_delivery → delivered |
| `timestamp` | TEXT | ISO format datetime |

---

## 8. Menu Data

| Category | Items | Price Range (PKR) |
|---|---|---|
| **Burgers** | Zinger, Chicken, Beef, Chapat Roll, BBQ, Double Zinger | 350–650 |
| **Pizza** | Chicken Fajita (M/L), Tikka (M/L), Pepproni (M/L), Veggie (M/L), Supreme (M/L) | 750–1500 |
| **Sides** | Fries (Regular/Large), Nuggets, Wings, Coleslaw, Garlic Bread | 150–400 |
| **Deals** | 5 combo deals (Deal 1–5) with item breakdowns | 600–2500 |
| **Drinks** | Water, Soft Drinks (Can/Bottle), Juice, Lassi, Milkshake, Chai | 50–280 |
| **Desserts** | Gulab Jamun, Nutella Waffle, Brownie with Ice Cream | 150–300 |

---

## 9. Dashboard

The Streamlit dashboard (`dashboard.py`) provides:

- **Live order feed** — new orders appear automatically within 10 seconds
- **Status management** — staff can update order statuses: `pending` → `preparing` → `out_for_delivery` → `delivered`
- **Aggregate stats** — total orders, counts per status, total revenue
- **Filtering** — view orders by status
- **Order details** — expandable cards show customer info, items, total, payment method

---

## 10. Data Flow

### End-to-End Call Flow

```
[Customer speaks into microphone]
        │
        ▼
┌───────────────────┐
│   stt.record_audio │  VAD detects speech, records until 2s silence
│   stt.transcribe   │  Faster Whisper → text
└───────┬───────────┘
        │  "I want to order Deal 2"
        ▼
┌───────────────────┐
│   agent.ask_agent  │  Append HumanMessage to history
│   ChatMistralAI    │  LLM generates response (may include tool calls)
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│   Tool Call Loop   │  e.g., get_menu(category="deals")
│   MCP Client       │  → MCP Server (stdio)
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│   agent.ask_agent  │  Re-invoke with ToolMessage
│                    │  LLM generates next response
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│   tts.speak        │  Kokoro TTS → audio → speakers
└───────────────────┘
        │
        ▼
[Customer hears Aisha's reply]
        │
        ▼
    (loop continues until "goodbye" or similar keyword)
```

### Order Persistence Flow

```
Customer: "Confirm the order"
        │
        ▼
┌───────────────────────┐
│   save_order() tool   │  Called by LLM via MCP
│   MCP Server          │  INSERT INTO orders
└───────┬───────────────┘
        │
        ▼
┌───────────────────────┐
│   SQLite orders.db    │  Order saved with status "pending"
└───────┬───────────────┘
        │
        ▼
┌───────────────────────┐
│   Streamlit Dashboard │  Reads DB, displays new order within 10s
│   (staff updates      │  Staff → update_status() → DB updated
│    statuses inline)   │
└───────────────────────┘
```

---

## 11. Configuration

### Environment Variables (`.env`)

```
MISTRAL_API_KEY="<your-mistral-api-key>"
```

### Hardcoded Configuration

| File | Constant | Value |
|---|---|---|
| `stt.py` | `SAMPLE_RATE` | 16000 |
| `stt.py` | `SILENCE_THRESHOLD` | 0.01 (amplitude) |
| `stt.py` | `SILENCE_DURATION` | 2.0 seconds |
| `stt.py` | `MAX_DURATION` | 30 seconds |
| `stt.py` | Whisper model | `"small"`, int8 |
| `tts.py` | Kokoro lang_code | `"a"` (American English) |
| `tts.py` | Kokoro voice | `"af_heart"` |
| `agent.py` | LLM model | `"mistral-small-2503"` |
| `agent.py` | End keywords | goodbye, bye, thank you, shukriya, khuda hafiz, that's all, nothing else |
| `dashboard.py` | Refresh interval | 10 seconds |

---

## 12. How to Run

### Prerequisites

- Python 3.11+
- A Mistral AI API key ([console.mistral.ai](https://console.mistral.ai))

### Setup

```bash
# Create and activate virtual environment
python -m venv myenv
.\myenv\Scripts\Activate

# Install dependencies
pip install -r requirements.txt

# Set API key
# Create .env file with: MISTRAL_API_KEY="your_key_here"
```

### Run

**Terminal 1 — Voice Agent:**
```bash
python main.py
```

**Terminal 2 — Restaurant Dashboard:**
```bash
streamlit run dashboard.py
```
Opens at `http://localhost:8501`

---

## 13. Sample Conversation

```
Aisha: Assalamu Alaikum! Thank you for calling Zaiqa Restaurant.
       I'm Aisha, how can I help you today?

Customer: I want to order some food.

Aisha: Ji zaroor! What would you like to order?
       We have burgers, pizzas, deals, and much more.

Customer: Give me Deal 2 and a Nutella Waffle.

Aisha: Bilkul! Deal 2 includes 2 Zingers, Large Fries, and 2 Drinks
       for 1300 rupees, plus Nutella Waffle for 300 rupees.
       Total comes to 1600 rupees. Shall I confirm this order?

Customer: Yes, confirm it.

Aisha: Can I get your name, delivery address, and contact number?

Customer: Ahmed, Block 5 Gulshan, 0312-1234567.

Aisha: And payment method — Cash, EasyPaisa, or JazzCash?

Customer: Cash on delivery.

Aisha: [calls save_order() → order saved to SQLite]
       Your order is confirmed, Ahmed! Order ID: ZQ-20250516153022.
       Estimated delivery time is 30 to 45 minutes.
       Shukria for ordering from Zaiqa! Khuda Hafiz!
```

---

## 14. Future Roadmap

The project documentation (`updated.md`) describes an aspirational **multi-agent architecture** upgrade:

| Feature | Current | Planned |
|---|---|---|
| Agent Architecture | Single agent + 1 LLM | LangGraph Supervisor → 3 specialist agents |
| MCP Servers | 1 server | 5 specialized servers (order, menu, complaint, inventory, analytics) |
| Database Tables | 1 (orders) | 4 (orders, complaints, inventory, daily_analytics) |
| Dashboard | Basic order management | Multi-tab with Plotly charts (trends, inventory, complaints) |
| Logging | `print` statements | Python logging module |
| Error Handling | Minimal | Full try/except + retries + input validation |
| Code Organization | Flat (all in root) | Structured (`agents/`, `core/`, `dashboard/`, `data/`, `logs/`) |
