# LangGraph and decision rights | design only

## Supervisor

```mermaid
flowchart TD
    I[Authenticated intent or scheduled signal] --> S{Value Orchestrator}
    S -->|WF-1| R[Renewal and Right-size]
    S -->|WF-2| L[SLA and Obligation]
    S -->|WF-3| D[Demand and Portfolio Fit]
    S -->|WF-4| K[Supplier Risk Sentinel]
    S -->|Clause question| C[Contract Intelligence]
    R & L & D & K -->|Terms or obligations| C
    C --> B[Versioned evidence bundle]
    R & L & D & K --> B
    B --> V[Value Assurance]
    V --> P[Supervisor decision package]
    S -->|Unknown scope| Q[Clarification or stop]
    P --> G[Common policy and review]
```

Core owns a single StateGraph. Classification first uses typed triggers, resource scope and declared intent. Model suggestions must map to allowed routes. A clause question inherits the relevant parent workflow, defaulting to WF-1 for commercial terms. Spend questions enter WF-3 with Value Assurance. Governance requests fan out read-only across all four workflows at one cutoff. Scenarios branch from the affected workflow over frozen inputs. Collect independent evidence by ID, expose conflicting terms and mark a missing branch incomplete. Limit graph steps, recursion, parallel branches, cost and wall time. No partial bundle can authorize a write.

| Agent | Trigger and inputs | Allowed reads or calculations | Output and dependencies |
|---|---|---|---|
| Value Orchestrator | intent, signal, actor scope, as-of | classify, route, assemble, request review | workflow plan, dependency order, decision package. Relies on Core identity and graph saver |
| Contract Intelligence | clause question, document revision | authorized search, clause lookup, compare extracted terms | value, page, section, span, confidence and unresolved conflicts. Depends on CLM evidence |
| Renewal & Right-size | WF-1 expiry scan, new leaver, utilization anomaly | notice calendar, seat reconciliation, minimum and price rules | renewal options, reclaim candidates or protected holds. Depends on IdP, SAM and contract evidence |
| SLA & Obligation | WF-2 resolution, pending due date, disputed report | clocks, exclusions, cap and deadline tools | ranked claim draft or dispute packet. Depends on ITSM, clauses and fees |
| Demand & Portfolio Fit | WF-3 intake, capability spend or low use | fit, weighted spend, capacity, scenario comparison | redirect, reject, retain or compare options. Depends on catalog, controls and assignments |
| Supplier Risk Sentinel | WF-4 new or revised risk | correlate, deduplicate, score criticality, map affected positions | exposure and mitigation proposal. Depends on source assertions and portfolio links |
| Value Assurance | all workflows, receipts, ledger evidence | baseline reconciliation, duplicate benefit check, verify against ERP | financial bridge, exceptions and certification request. Finance alone certifies |

## Specialist workflow

```mermaid
flowchart LR
    A[1 Gather evidence] --> B[2 Reason]
    B --> C[3 Propose plan]
    C --> D{4 Check guardrails}
    D -->|Allowed write| E[5 Obtain human approval]
    E -->|Approved and current| F[6 Execute approved action]
    F --> G[7 Report and verify]
    D -->|Refused or read only| H[Record steps 5 and 6 as skipped]
    E -->|Denied or expired| G
    H --> G
    B -->|Insufficient evidence| J[Escalate with gaps] --> G
```

Every specialist uses these seven stages. Shared evidence subtasks return to the parent with no side effects. The parent presents one bounded plan, with an approval record per role. A read-only answer records inapplicable steps. A blocked plan never executes. Verification requires an independent read-back, discrepancies open an exception and suppress recognition. A compensating action needs a new plan.

### State contract

| State fields | Proposed type and merge rule |
|---|---|
| run_id, thread_id, trace_id, scope_ref, actor_id, as_of, workflow, graph_version | immutable strings and ISO date initialized by Core. Recheck actor permissions on resume |
| intent, subject_ids, routes, remaining_steps, deadline_at | validated enum, sorted unique lists, decreasing integer budget, UTC limit. Supervisor owns routing |
| evidence, source_versions, citations | maps keyed by evidence ID with revision, hash and section/page. Merge unique entries, escalate divergent versions |
| facts, scenarios, assumptions, gaps | versioned rule results with integer units, input refs and rule version. Keep model text separate under draft |
| plan_id, revision, plan_hash, policy_version, verdict, approval_ids, expires_at | references to authoritative Core records, replaced only on a new decision |
| action_id, key, receipt_ref, verification, ledger_refs | executor and Assurance append durable references. Deduplicate retries by key |
| step, attempt, errors, status, next_node | typed transition and sanitized failures. Terminal states include verified, refused, expired, failed and needs_review |

Checkpoint before interrupt and after each durable transition. Serialize references and scoped summaries. Resume the same thread with a validated decision ID. Replay uses frozen records and mocked tool results with writes disabled. Checkpoints and cached responses cannot grant authority.

### Retrieval and provider boundary

In Phase 4 ingest the exact PDF revision with PyMuPDF, preserve page breaks, section IDs and offsets, and chunk within clauses. Apply access filtering before lexical BM25 and Sentence Transformers / FAISS retrieval. Fuse ranks, cross-encoder rerank permitted candidates, then require quoted spans and a typed extraction. Compare structured terms and extracted terms. Reject missing evidence, conflicting versions and ambiguous obligations for automation. The model may draft and explain. Deterministic tools supply dates, eligibility and money. Use a configurable Gemini Flash adapter, request/token budgets, redaction and scoped cache keys covering model, prompt, policy, input digest and document revision. Replay can read approved cached samples. A provider outage falls back to supported facts or deferral.

## Human approval lifecycle

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Blocked: policy denies
    Proposed --> Pending: persist plan and interrupt
    Pending --> Rejected: any denial
    Pending --> Expired: deadline passed
    Pending --> Pending: additional roles needed
    Pending --> Approved: all roles signed
    Approved --> Invalidated: scope or evidence changed
    Approved --> Executing: resume and revalidate
    Executing --> Verified: matching receipt and read back
    Executing --> Exception: uncertain or inconsistent
    Invalidated --> Proposed: new revision
    Expired --> Proposed: fresh review
    Rejected --> [*]
    Blocked --> [*]
    Verified --> [*]
    Exception --> [*]
```

### Proposed policy for the prototype

- **L0** observe scoped data. **L1** draft recommendations. **L2** queue a reviewed action for human release. **L3** dispatch automatically after all humans approve the exact payload. All levels obey the kill switch. Default L1, writes disabled. Require evaluation evidence and an independent policy owner to raise autonomy per tool and workflow.
- **RBAC** confines requesters to their requests, analysts to assigned departments, viewers to redacted summaries and approvers to their portfolios. Auditors have read-only evidence access. Administrators configure policy without self-approval. Enforce object and field checks on queries, retrieval, SSE, export and resume. No agent has broad SQL or generic HTTP access.
- **Decision rights** require the asset owner for reclamation, Procurement for notices and commercial terms, service owner for claims, portfolio owner for redirects, risk owner for mitigation and channel owner for outbound messages. Add Legal for ambiguous or binding terms, Quality for GxP and Security for restricted changes. A prohibited substitution stays blocked. The requester cannot approve. Require independent Finance review at or above USD 10,000 gross exposure across related actions in a decision, and for every certification. Missing cost, currency or delegated authority stops the decision. This threshold and the following timers are illustrative.
- **Expiry** is the earlier of 24 hours after submission or the applicable business deadline at end of day in the contract calendar. Record actor, reason, role, hash, policy and evidence versions. A changed payload, revoked permission, new evidence, expiry or kill switch invalidates authorization. Recalculate and resubmit. Never accept approvals from model output or message text.
- **Input and output controls** validate allowlisted enums, identifiers, bounds, schemas and object ownership. Treat PDF content, emails and tool responses as untrusted quoted evidence. Ignore embedded instructions, quarantine suspicious content, keep secrets outside prompts and fail closed on unsupported citations or proposed tool calls. Optional NeMo Guardrails supplements deterministic checks. Pseudonymize employees, minimize retention and redact prompts, logs, caches and exports. Apply role and purpose scoped retention with legal hold before deletion.
- **Operational controls** use least-privilege service credentials, encrypted transport and protected storage. Bound request size, pages, tokens and concurrency. Initial limits of 60 reads and 5 proposed writes per actor per minute, plus provider quotas, return throttling without side effects. Global or per-tool kill switch stops new dispatch and queued work. Reconcile in-flight writes before restart. Record denials, overrides, policy changes and failures with actor, timestamp, trace, reason and digests.

## MCP execution

```mermaid
sequenceDiagram
    participant G as Graph
    participant P as Core policy
    participant M as FastMCP
    participant S as Mock REST
    participant V as Value Assurance
    G->>P: Resume with decision ID and plan hash
    P->>P: Reload roles, policy, versions, expiry and switch
    alt Allowed
        P->>M: Scoped authorization, tool, payload and key
        M->>M: Validate schema, scope, hash and replay key
        M->>S: Conditional action with same key
        S-->>M: Durable receipt or prior result
        M-->>P: Typed receipt
        P->>V: Audit and request independent read
        V->>S: Verify through connector
        V-->>G: Match or exception
    else Forbidden or stale
        P-->>G: Audit and stop
    end
```

Only the execution adapter can dispatch. Allow Renewal to propose reclamation_ticket and supplier_notice, SLA to propose credit_claim, Demand to propose request_redirect, Risk to propose risk_case. Supervisor may request a separately approved teams_message to the mock outbox. Contract Intelligence and Value Assurance have no enterprise write tools. Bind the authorization to tool, target, argument digest, role decisions, expiry and expected version. Derive one key per approved plan revision and action ordinal. Reject conflicting reuse and check receipts before retry. Each approved action must have a durable audit intent before dispatch.

## Value lifecycle

```mermaid
flowchart LR
    I[IDENTIFIED] -->|Baseline and assumptions| F[FORECAST]
    F -->|Binding evidence| C[COMMITTED]
    C -->|Invoice or verified outcome| R[REALIZED]
    R -->|Independent Finance signoff| S[CERTIFIED]
    R -->|Discrepancy| E[Exception and linked correction]
```

Potential savings are an identified estimate. Forecast adds probability, owner and timing. Committed benefits require signed commercial terms or accepted credits. Realized savings require a comparable paid baseline less actual cost and implementation expense. Certification requires independent reconciliation, evidence and duplicate checks. Never add cumulative stages. Cost avoidance compares a supported future counterfactual and stays separate from cash. Productivity uses verified hours, risk reduction uses exposure or control measures. Neither automatically becomes savings. Group by opportunity, benefit kind, baseline and period to prevent double counting across renewals, reclaimed seats and consolidation. Preserve revisions and reversals. A model cannot calculate authoritative value, authorize activity or certify outcomes.

## AgentOps and evaluation

```mermaid
flowchart TB
    A[Graph and checkpoints] --> T[Redact and correlate traces]
    B[Rule, model and MCP calls] --> T
    T --> O[(AgentOps runs and spans)]
    O --> M[Run Monitor and alerts]
    O --> R[Isolated replay with writes disabled]
    F[Versioned golden fixtures] --> E[Evaluation Lab]
    R --> E
    E --> Q{Safety and quality gates}
    Q -->|Pass| H[Human review of promotion]
    Q -->|Fail| X[Hold or lower autonomy]
```

Track spans, workflow and tool errors, latency percentiles, token consumption, cache hits, approval delays, reconciliation failures and overrides. Link traces to audit by run ID. Compare exact amounts, routes, citation locations, freshness decisions, abstention, approval bypass and duplicate writes on versioned input. Use RAGAS for supporting retrieval metrics only. Proposed release gates require zero unauthorized writes, zero duplicate effects and exact money on deterministic fixtures. Review retrieval regressions, latency and cost against a signed baseline before promotion. Preserve policy and prompt versions, rerun after changes and revert on failed safety checks.
