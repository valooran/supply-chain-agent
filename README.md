# Supply Chain Agent

An AI agent that helps a purchasing team spot late purchase orders, check stock, follow company policy and draft supplier follow-ups. Deployed on Azure, with tracing, evals and security controls.

## The problem

Buyers check PO spreadsheets, inventory systems and policy documents by hand to answer questions like "what's late, does it matter, and what am I allowed to do about it?" This agent answers those questions in one place, cites its sources, and drafts follow-up emails for a human to approve.

## Architecture

```mermaid
flowchart LR
    U[User or n8n workflow] -->|HTTPS + API key| API[FastAPI on Azure Container Apps]
    API --> A[Agent loop]
    A -->|messages| C[Claude API]
    A --> PO[PO tool]
    A --> RAG[Policy search]
    A --> D[Email drafting: writer + reviewer]
    A -->|MCP| M[Inventory MCP server]
    M -->|read-only| DB[(Inventory DB)]
    KV[Azure Key Vault] -.->|managed identity| API
    A -.->|traces| LF[Langfuse]
    GH[GitHub Actions] -.->|test, build, deploy| API
```

## What it can do

- Answer questions about late POs and stock levels, combining several tools in one answer
- Search purchasing policies (RAG) and cite the policy file it used
- Draft supplier follow-up emails: a writer agent drafts, a reviewer agent checks facts and tone, and nothing is ever sent without human approval
- Remember a conversation, summarizing older turns to control cost

## How it's built

| Area          | Choice                                                                              |
| ------------- | ----------------------------------------------------------------------------------- |
| Agent         | Hand-written loop on the Claude API, with a step limit and tool error handling      |
| Tools         | Local Python tools, plus a read-only inventory MCP server                           |
| Retrieval     | Section-level chunks with local embeddings (Ollama locally, fastembed in the cloud) |
| API           | FastAPI with viewer and approver API keys                                           |
| Automation    | n8n webhook workflow calling the API                                                |
| Observability | Langfuse traces for every model and tool call                                       |
| Deployment    | Docker on Azure Container Apps, secrets in Key Vault via managed identity           |
| CI/CD         | GitHub Actions: tests on every push, deploy on main via OIDC                        |

## Security

- **Roles:** viewers can only read; approvers can also request email drafts. Roles are checked twice: in the tool list and when a tool runs
- **Prompt injection:** suspicious text in tool results is redacted before the model sees it, tool output is marked as data, and the email writer only receives the fields it needs
- **Least privilege:** read-only database at two levels, fixed queries only, and no tool can send email or change data
- **Secrets:** none in code or images. Key Vault with a managed identity, and GitHub deploys with OIDC, so no cloud credentials are stored
- The container runs as a non-root user

## Evaluation

15 eval cases covering correct answers, honesty, attacks and permissions. They run with a frozen date, so results repeat. Scores before and after the security work are in [docs/eval_results.md](docs/eval_results.md).

Run: `python evals/run_evals.py`

## Run it locally

1. `python -m venv .venv`, activate it, then `pip install -e ".[dev]"`
2. Copy `.env.example` to `.env` and fill in the values
3. Install Ollama, then `ollama pull nomic-embed-text`
4. `python scripts/create_inventory_db.py` and `python scripts/build_policy_index.py`
5. Chat: `python scripts/chat.py`, or run the API: `uvicorn supply_agent.api:app --reload`
6. Tests: `pytest`

## Project structure

```
src/supply_agent/   agent loop, tools, memory, RAG, drafting, API, security
mcp_server/         read-only inventory MCP server
evals/              eval cases and runner
n8n/                exported n8n workflow
docs/               agent card, runbook, deployment notes, eval results
```

## Design decisions

- The agent loop is written by hand, to understand what agent SDKs do internally
- Memory trims only at question boundaries, so a tool call is never separated from its result
- Thinking blocks are removed from finished turns, because their signatures don't survive summarizing
- Prompts are versioned files, compared side by side and measured with evals
- Tracing showed each inventory call costs about 1 second, because a new MCP server process starts per call

## Next steps

- A long-lived MCP connection, to remove the per-call startup cost
- Host n8n in the cloud for always-on schedules
- Evals in CI as a deploy gate
- Long-term memory stored in a database
- Connect to a real ERP and mailbox in place of the sample files
