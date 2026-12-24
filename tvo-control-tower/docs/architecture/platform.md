# Technology Value Control Tower | target architecture

The Phase 1 brief and the supplied image of TVO Prototype Architecture Pack v2 page 1 establish this design. The five-state ledger expands the abbreviated diagram with FORECAST as the brief requires. AgentOps retains checkpoint references while the saver owns state. Ports and role names follow the brief. Contracts and limits below are proposals pending full document review. No process runs in Phase 1.

## High-level architecture

```mermaid
flowchart TB
    S[ITSM / ERP and P2P / CLM / SaaS / IdP / risk / messaging] --> I[REST connectors and quality gate]
    I --> V[(Connected value model)]
    V --> R[Deterministic rules as tools]
    V --> D[Contract extraction and scoped retrieval]
    R <--> O[LangGraph supervisor and specialists]
    D --> O
    O <--> L[Guarded Gemini adapter and replay cache]
    O --> G[Policy and decision rights]
    G --> H[Human review and graph interrupt]
    H <--> U[React decision surfaces]
    H --> P[Resume and revalidate]
    P --> M[MCP execution]
    M -->|REST write| S
    M --> A[Receipts and immutable audit]
    V --> F[Value Assurance and ledger]
    A --> F
    F --> U
    O -.-> E[AgentOps traces and evaluation]
    M -.-> E
    G -.-> A
```

Adapters reconcile identities and retain source evidence. Rules calculate signals and facts on demand. Specialists request authorized evidence and propose changes. Retrieval returns section/page spans with provenance. The model adapter receives redacted context. Policy resolves authority from the authenticated session and current records. Reviewers inspect the exact diff, expiry, sources and amounts. A receipt triggers independent read-back and reconciliation. Finance certifies supported outcomes.

## Low-level components

```mermaid
flowchart LR
  subgraph Web[5173 React / Vite / TypeScript / Tailwind]
    UI[Control Tower / Decision Room / Value Ledger / Requester Portal / Admin Console]
  end
  subgraph Core[8000 FastAPI / Uvicorn]
    API[RBAC API and SSE]
    JOB[APScheduler]
    ING[Connectors]
    DOM[Services / rules / policy / repositories]
    LG[LangGraph runtime]
    AI[LangChain / model adapter / RAG]
    MC[LangChain MCP Adapters]
    API --> DOM
    JOB --> ING --> DOM
    DOM <--> LG
    LG <--> AI
    DOM --> MC
  end
  subgraph Mock[8100 FastAPI]
    SRC[Source resources and outbox] --> SD[(sources.db)]
  end
  subgraph Execution[8200 FastMCP]
    TOOL[Scoped action handlers]
  end
  UI <-->|JSON and SSE| API
  ING -->|read| SRC
  MC -->|MCP over HTTP| TOOL
  TOOL -->|write with key| SRC
  DOM --> TV[(tvo.db)]
  LG --> CP[(checkpoints.db)]
  API --> OPS[(agentops.db)]
  LG --> OPS
  TOOL -.->|receipt| MC
```

One Core process hosts scheduler, graph and API during prototyping. Mock owns source mutations and replay receipts. Only Core opens the other three stores, with separate repository, saver and telemetry writers. Web and MCP have no database access. The Admin Console separates Integration Hub, Data Explorer, Contract Viewer, MCP Registry, Agent Studio, Workflow Runner, Run Monitor, Evaluation Lab and Guardrails by role. Bind locally and allow only the configured web origin.

## Proposed contracts

JSON uses ISO dates, UTC instants, opaque IDs, integer cents and currency. Require scoped credentials and request ID. Derive actor and organization from identity. Mutations carry Idempotency-Key and expected resource version. Return request_id and version. Use 422 for bad input, 401/403 for identity or scope, 404 for inaccessible IDs, 409 for conflicting replay or stale versions, 410 for expired decisions and 429 with Retry-After for quotas. Return stable error codes and safe detail.

| Caller → owner | Contract | Result |
|---|---|---|
| Adapter → Mock | GET /v1/{resource}?after=cursor&limit=100 for allowlisted resources | records with source_id, version, changed_at, tombstone, next_cursor, watermark |
| Adapter → Mock | GET /v1/contracts/{id}/document?version=n | scoped PDF bytes, checksum and revision |
| Web → Core | GET /v1/positions?as_of=date&supplier_id=id&cursor=c | authorized positions, freshness, evidence IDs, next_cursor |
| Web → Core | POST /v1/runs with intent, subject_ids, as_of | 202 with run_id, thread_id and events URL |
| Web → Core | GET /v1/runs/{id}/events with Last-Event-ID | text/event-stream with sequence, event type and safe status or approval ID. Resume from audit projection or refresh state |
| Web → Core | GET /v1/recommendations/{id} | plan, evidence links, policy version, hash, required roles and expiry |
| Web → Core | POST /v1/approvals/{id}/decisions with decision, reason, plan_hash, version | recorded decision, remaining roles and status. Resume internally after commit |
| Core → MCP | POST /mcp via tools/call with scoped tool, action_id, authorization, payload, key | typed receipt, external_id, status and observed version |
| MCP → Mock | POST /v1/{resource}/{id}/actions with verb, payload, expected_version | durable receipt. GET /v1/receipts/{key} resolves timeouts |
| Web → Core | GET /v1/value?period=YYYY-MM&kind=k | scoped value transitions with evidence and certification status |

Bound reads by page, timeout and limited backoff. Resolve unknown writes by receipt lookup and read-back, escalate if unresolved. SSE carries progress only. Recover state from checkpoint and reconcile action status before resuming. External I/O stays outside database transactions. Audit and business changes commit together. An audit failure blocks mutation.

## Enterprise integration

```mermaid
flowchart LR
  F[Fixture CSVs and PDFs] -->|Phase 2 seed| S[(Mock source tables and document manifest)]
  S --> A[Scheduled or manual cursor reads]
  A --> Q{Schema / identity / freshness}
  Q -->|invalid| X[Quarantine with reason]
  Q -->|valid| N[Normalize and deduplicate by version]
  N --> T[Commit canonical changes and lineage]
  T --> W[Advance watermark and sync log]
  T --> V[Scoped value_position and evidence queries]
  V --> R[Rules and workflow input]
  X -->|review and replay| Q
```

IdP supplies staff and cost centers. SaaS supplies products, purchases, assignments and metering. CLM supplies terms and documents. ERP supplies posted amounts. ITSM supplies incidents, portfolio management supplies capabilities and intake, and supplier management supplies counterparties and risk. Mock Email/Teams captures outbound communications. Load dimensions before dependents. Keep historical revisions for evidence. Late revisions invalidate affected proposals. Agents query narrow canonical projections via repositories. CSVs only seed Mock.

## Technology adoption

Each row adds to the prior foundation. Later dependencies stay out of requirements.txt.

| Phase | Technologies and purpose |
|---|---|
| 1 | Python standard library for fixtures, dates, integer money and checks. ReportLab for typesetting, pypdf for verification |
| 2 | FastAPI, Uvicorn, SQLite, SQLAlchemy repositories and migrations, Pydantic schemas, Pandas batch reconciliation and Pytest. Mock and Core first |
| 3 | LangGraph supervisor and SQLite saver, LangChain model interface, configurable Gemini Flash, FastMCP, LangChain MCP Adapters, APScheduler, SSE, React, Vite, TypeScript and Tailwind review UI |
| 4 | PyMuPDF parsing, Sentence Transformers embeddings, FAISS and BM25 retrieval, cross-encoder reranking, optional NeMo Guardrails for language, RAGAS retrieval checks |
| 5 | Reuse rules, approval and MCP for timed SLA claims |
| 6 | SQLAlchemy and Pandas for portfolio comparisons and demand |
| 7 | Scheduler and graph for risk correlation and escalation |
| 8 | Projections, SSE and ledger for governance and spend |
| 9 | Python scenario arithmetic, graph branching and controlled comparisons |
| 10 | Pytest and RAGAS gates, operational monitoring and four-service deployment |

Domain services accept typed repository, model and clock interfaces. Isolate dialects, transactions and views in persistence adapters. For PostgreSQL migrate money to BIGINT and UTC to timestamptz, recheck concurrent uniqueness and compare projected totals. Select model via configuration. Validate structured output at the adapter boundary and regression-test replacements.
