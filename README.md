# 🌿 ShopWise — AI Shopping Intelligence

> **TALK-N-OPS AI Buildathon Submission** | Track: *Evals for Deployed Multi-Agent Systems*

**ShopWise** is a zero-catalog AI shopping assistant and a domain benchmark for the buildathon's core question:
> *"Is a cheaper LLM good enough for real-world multi-agent shopping intelligence tasks?"*

## Design direction

The interface uses warm beige and soft ivory surfaces, warm grey/charcoal/stone neutrals, and muted red, blue, and green accents for a clean grocery-shopping feel. The asset-pack HTML and SVG starter templates are separate from the runnable application code in this repository.

---

## Problem Statement

Grocery shoppers can't easily tell which product gives them the best value. A smaller package might be cheaper, or might be shrinkflation. Reviews are gamed. Labels use inconsistent units. ShopWise solves this with a live multi-agent AI pipeline — and benchmarks whether cheap models can do it reliably.

---

## Architecture Overview

```
                     ┌─────────────────────────────────┐
                     │        ShopWise Frontend         │
                     │     (Next.js + Tailwind CSS)     │
                     └───────────┬─────────────────────┘
                                 │ REST / WebSocket
                     ┌───────────▼─────────────────────┐
                     │       FastAPI Orchestrator        │
                     │   (Agent Router + Session Mgmt)  │
                     └──┬────┬────┬────┬────────────────┘
                        │    │    │    │
           ┌────────────┘    │    │    └───────────────────┐
           ▼                 ▼    ▼                        ▼
  ┌──────────────┐  ┌──────────────┐  ┌─────────────┐  ┌──────────────────┐
  │  Discovery   │  │  Unit Price  │  │   Review    │  │  Receipt / Bill  │
  │    Agent     │  │  Comparison  │  │Intelligence │  │  Analytics Agent │
  │              │  │    Agent     │  │    Agent    │  │                  │
  └──────────────┘  └──────────────┘  └─────────────┘  └──────────────────┘
                                                                 │
                     ┌───────────────────────────────────────────┘
                     ▼
           ┌──────────────────────┐
           │   Nasiko Eval Lab    │   ← Buildathon Submission Core
           │  (Model Benchmarker) │
           │  LLM Router + Grader │
           └──────────────────────┘
```

---

## Agents

| Agent | Responsibility |
|---|---|
| **Product Discovery Agent** | Zero-catalog product lookup from barcode/name/image. Fetches specs, weight, ingredients via web. |
| **Unit Price Comparison Agent** | Normalizes all products to cost/100g or cost/100mL. Detects shrinkflation. Flags misleading promotions. |
| **Review Intelligence Agent** | Scrapes and clusters multi-platform reviews. Filters sponsored/astroturfed content. Scores authenticity. |
| **Shopping Advisor Agent** | Multi-turn conversational assistant with user preference memory (diet, budget, brands). |
| **Receipt Analysis Agent** | OCR parses uploaded store receipts. Extracts line-items, computes month-on-month price changes. |
| **Spending Analytics Agent** | Aggregates savings, tracks favorite products, surfaces inflation trends over time. |

---

## Buildathon Eval Suite (Nasiko Integration)

The **Evaluation Lab** is built into ShopWise and can send its model calls through Nasiko's OpenAI-compatible LLM Router. It is a domain benchmark runner; it is not Nasiko's native replay-evals pipeline.

### Task Domains

Current task files are a starter dataset, not 100 completed or independently validated tasks. See [BUILDATHON_STATUS.md](BUILDATHON_STATUS.md) for the remaining dataset, router, and submission work.

### Candidate Models
- `gpt-4o` (Frontier baseline)
- `claude-3-5-sonnet` (Mid-tier frontier)
- `gemini-1.5-flash` (Target cheap candidate)
- `llama-3.1-8b-instruct` (OSS cheap candidate)

### Metrics
- Accuracy / Success Rate (%)
- Avg Latency (ms)
- Cost per 1,000 tasks (USD)
- Failure cause taxonomy (hallucinated quantity, math error, missed constraint)

---

## ElevenLabs Voice Integration

Voice mode uses the official ElevenLabs Conversational AI React SDK and is required for the buildathon voice demo:
- Speak product names in-store for instant comparison
- Voice feedback on best-value verdict
- Ambiguity handling eval: spoken quantities like *"two and a half pounds"* tested across all models

Configure `ELEVENLABS_API_KEY` and `ELEVENLABS_AGENT_ID` in `backend/.env`. The backend uses the API key to request a short-lived signed session URL; the key is never sent to the browser. Create/configure an ElevenLabs Conversational AI agent with the ShopWise shopping-assistant instructions, then restart the backend after setting these values. Microphone access and a secure browser context (HTTPS, or localhost) are required.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router), Tailwind CSS, shadcn/ui |
| Backend | FastAPI (Python 3.11), async agents |
| Agent Orchestration | LangChain / LangGraph (multi-agent swarm) |
| LLM Router | Nasiko LLM Router (OpenAI-compatible) |
| Voice | ElevenLabs Conversational AI SDK |
| OCR | Tesseract / Google Vision (receipt parsing) |
| Storage | SQLite (dev) / PostgreSQL (prod) for session memory |
| Eval Runtime | ShopWise task runner with deterministic graders and optional Nasiko-routed model calls |

---

## Quickstart

```bash
# Clone & install
git clone https://github.com/your-org/shopwise
cd shopwise

# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env # configure Nasiko router and required ElevenLabs voice credentials
uvicorn main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

For buildathon evals, configure `NASIKO_LLM_ROUTER_URL` and `NASIKO_LLM_ROUTER_API_KEY` in `backend/.env` and use model names configured in Nasiko. The eval report leaves cost blank unless the router response includes an actual cost. Without the router, direct-provider or demo runs are exploratory and must not be presented as Nasiko results.

The deployable A2A advisor package is in [`nasiko-agent/`](nasiko-agent/README.md). See [BUILDATHON_STATUS.md](BUILDATHON_STATUS.md) for the measured dataset scope and submission checklist.

---

## Project Structure

```
ShopWise/
├── backend/
│   ├── main.py                  # FastAPI app entrypoint
│   ├── agents/
│   │   ├── discovery.py         # Product Discovery Agent
│   │   ├── unit_price.py        # Unit Price Comparison Agent
│   │   ├── review_intel.py      # Review Intelligence Agent
│   │   ├── advisor.py           # Shopping Advisor (chat) Agent
│   │   ├── receipt.py           # Receipt Analysis Agent
│   │   └── analytics.py         # Spending Analytics Agent
│   ├── routers/
│   │   ├── compare.py           # /api/compare endpoint
│   │   ├── chat.py              # /api/chat WebSocket
│   │   ├── receipt.py           # /api/receipt upload
│   │   └── evals.py             # /api/evals Nasiko bridge
│   ├── evals/
│   │   ├── grader.py            # Deterministic grading engine
│   │   └── runner.py            # Nasiko replay runner
│   └── requirements.txt
├── frontend/
│   ├── src/app/                 # Next.js App Router pages
│   ├── src/components/          # ShopWise UI components
│   └── src/lib/                 # API clients & hooks
├── evals/
│   ├── tasks/                   # 100 benchmark task JSON files
│   └── results/                 # Eval run outputs
└── README.md
```

