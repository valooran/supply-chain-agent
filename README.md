![CI](https://github.com/valooran/supply-chain-agent/actions/workflows/ci.yml/badge.svg)

# Supply Chain Agent

An AI agent that helps a purchasing team track late purchase orders, check stock and follow company policy. Built from scratch on the Claude API.

## Architecture

```
User question
   │
   ▼
Agent loop (agent.py) ──► Claude API (llm.py)
   │  runs the tools Claude asks for
   ├── read_purchase_orders → purchase_orders.csv
   ├── query_inventory      → inventory.db (SQLite)
   └── search_policies      → policy index (local embeddings via Ollama)

Memory (memory.py): recent turns kept in full, older turns summarized
```

## Setup

1. `python -m venv .venv` and activate it
2. `pip install -e ".[dev]"`
3. Copy `.env.example` to `.env` and add your API key
4. Install Ollama, then `ollama pull nomic-embed-text`
5. `python scripts/create_inventory_db.py`
6. `python scripts/build_policy_index.py`

## Usage

- Chat: `python scripts/chat.py`
- One question: `python scripts/ask_agent.py "Which POs are late?"`
- Tests: `pytest`

## Design decisions

- Hand-written agent loop with a step limit, so a confused agent can't loop forever
- Tool errors are returned to the model instead of crashing
- Read-only tools, and the prompt refuses actions it can't take
- Versioned prompt files, compared side by side (docs/prompt_comparison.txt)
- Memory trims only at question boundaries, so tool calls are never split
- Thinking blocks are stripped from finished turns
- Local embeddings, so retrieval costs nothing
- Ollama embedding calls are batched with a long timeout, and bypass any system proxy

## Next steps

MCP server for inventory, n8n trigger, tracing and evals, deployment on Azure.
