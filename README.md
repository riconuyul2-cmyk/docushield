# ⚖️ DocuShield

AI-Powered Legal Contract Risk Auditor — Multi-agent analysis pipeline using Xiaomi MiMo

## Overview

DocuShield is a production-grade legal contract auditing platform that uses multiple specialized AI agents to detect risk clauses, jurisdiction issues, missing protections, and ambiguous language. Built on top of Xiaomi MiMo's reasoning models, it orchestrates a 4-stage analysis pipeline that naturally consumes hundreds of thousands to millions of API tokens per day.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      DocuShield                          │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │ Clause   │  │ Risk     │  │ Juris    │  │Redline │ │
│  │ Extract  │  │ Scorer   │  │ Checker  │  │ Writer │ │
│  │ (Agent 1)│  │ (Agent 2)│  │ (Agent 3)│  │(Agent 4)│ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └───┬────┘ │
│       │              │              │             │      │
│       └──────────────┼──────────────┘             │      │
│                      │                            │      │
│               ┌──────▼──────┐              ┌──────▼────┐ │
│               │  Preprocess │              │ Synthesis │ │
│               │  & Chunking │              │  & Report │ │
│               └─────────────┘              └───────────┘ │
│                                                         │
│  ┌─────────────────────────────────────────────────────┐│
│  │              MiMo API (OpenAI-compatible)            ││
│  │         Token Tracking & Budget Management          ││
│  └─────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
```

## 🔥 Why It Consumes Millions of Tokens Daily

### 1. Multi-Agent Architecture

Each contract audit runs 4 specialized agents in sequence:

- **Clause Extractor**: Section parsing, entity extraction, definitional terms
- **Risk Scorer**: Liability caps, indemnity scope, termination triggers, exclusivity
- **Jurisdiction Checker**: Governing law, dispute resolution, cross-border conflicts
- **Redline Writer**: Plain-language redline suggestions with severity ratings

### 2. Chunked Analysis for Long Contracts

Contracts over 300 lines are split into overlapping chunks, analyzed independently by each agent, then synthesized. A 50-page MSA = 12 chunks × 4 agents = 48 API calls minimum.

### 3. Batch Processing

The batch reviewer processes multiple contracts in parallel, with configurable concurrency. Law firms processing 10+ contracts daily easily hit 3M+ tokens.

### 4. Interactive Legal Q&A

The built-in legal assistant answers contract questions with deep document context, consuming tokens on every interaction.

### Token Consumption Estimates

| Scenario | Contracts | Chunks | Agents | Tokens/Day |
|---|---|---|---|---|
| Single review | 1 | 3-4 | 4 | ~80K |
| Daily inbound monitoring | 5 | 15-20 | 4 | ~400K |
| Mid-firm workload | 10+ | 40+ | 4 | ~1.5M |
| Full pipeline (batch + QA) | 20+ | 80+ | 4+chat | ~3-8M |

## 🚀 Quick Start

### Backend (FastAPI)

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env  # Add your MiMo API key
uvicorn app.main:app --reload --port 8000
```

### Frontend (Static)

```bash
cd frontend
# Serve with any static server
python -m http.server 3000
# Or deploy to Netlify/Vercel
```

### Environment Variables

```bash
MIMO_API_KEY=your_xiaomi_mimo_api_key
MIMO_BASE_URL=https://api.xiaomimimo.com/v1
MIMO_MODEL=mimo-v2.5-pro
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/review` | Single contract review |
| POST | `/api/batch-review` | Batch contract review |
| POST | `/api/upload` | Upload .txt/.md file |
| POST | `/api/chat` | Legal Q&A |
| GET | `/api/stats` | Token usage statistics |
| GET | `/api/stats/history` | Usage history |
| GET | `/api/stats/trend` | Daily usage trend |

## 🛠️ Tech Stack

- **AI Model**: Xiaomi MiMo v2.5 Pro (flagship reasoning model)
- **Backend**: Python, FastAPI, OpenAI SDK
- **Frontend**: Vanilla JS, CSS3, Dark Theme
- **API Protocol**: OpenAI-compatible (works with Claude Code, Cursor, etc.)
- **Token Management**: Real-time tracking, budget enforcement, per-agent breakdown

## 📊 Daily Token Budget

DocuShield is designed to consume 1-8 million tokens daily through:

- **Continuous inbound contract monitoring** — auto-review every contract that lands in shared mailbox
- **Batch review processing** — parallel analysis of inbound MSAs, NDAs, SOWs
- **Deep clause analysis pipeline** — 4 agents × multiple document sections
- **Interactive Q&A** — legal team consultations on specific clauses
- **Redline generation** — professional plain-language redline reports

## License

MIT
