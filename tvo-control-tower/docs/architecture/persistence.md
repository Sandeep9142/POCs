# Persistence design | no databases initialized

## Conventions

The [field catalogue](../data_dictionary/catalogue.md) defines all columns, nullability, types, keys and checks for the 22 source tables in sources.db. Use file stems as source table names. Mirror the 15 original business entities, business_units, contract_terms, renewals and quality_cases with those names in tvo.db. The three additional decision snapshots use historical_opportunities, historical_approvals and historical_value_records in Core with their mutual foreign keys remapped accordingly. These are imported evidence only. Operational recommendations, approvals, opportunities and ledger_entries have the separate authoritative schema below. Never replay imported decisions or double count historical benefits. In this prototype source identifiers are also stable canonical keys. Map new systems through identity_map before upsert. One simulated organization per database set. Isolate additional organizations by database set until tenant partitioning and tests exist.

Below, unmarked fields are required TEXT, # marks the single primary key, ? means nullable, :i is INTEGER, :b BLOB, :j JSON serialized as TEXT with validity checks. A date or period uses ISO text, *_at is UTC RFC3339, booleans are 0/1. An arrow points to the referenced primary key. U(...) is unique. Use strict types, foreign keys enabled on every connection, RESTRICT deletes, FK indexes, and checked domains from the catalogue. Quantities are integers, rates are basis points, nonnegative prices and signed deltas are 64-bit cents. Round half up once at the stated calculation boundary. Never combine currencies without a separately evidenced FX rate.

## sources.db | Mock only

Add version:i, changed_at and deleted:i to each business table. Enforce monotone version per ID and index (changed_at, primary key) for cursor pulls. Store PDF bytes as read-only files via a manifest. Preserve natural keys from the catalogue.

```text
documents(#document_id, contract_id→contracts, revision:i, relative_path, sha256, changed_at, U(contract_id,revision))
receipts(#key, payload_hash, actor, target_type, target_id, version:i, result:j, created_at)
outbox(#message_id, receipt_key→receipts, channel, recipient_role, body_ref, status, created_at, U(receipt_key,channel,recipient_role))
```

Mock applies a version check, mutation and receipt atomically. Resource type and target are validated against an allowlist. Email and Teams stay simulated.

## tvo.db | Core services only

Add version:i, valid_from_at, retired_at? and lineage_id→lineage to each current business table. Keep prior row bodies and source hashes in lineage, including tombstones. Enforce nonoverlap of effective intervals by transactional close and insert. Each revision carries its own source and observed times. Refresh the current projection and watermark atomically with quarantine accounting. Evidence always pins a revision.

```text
sync_runs(#sync_id, system, resource, cursor_in?, cursor_out?, started_at, ended_at?, accepted:i, rejected:i, status)
identity_map(#mapping_id, system, resource, external_id, canonical_id, U(system,resource,external_id))
lineage(#lineage_id, sync_id→sync_runs, mapping_id→identity_map, source_version, canonical_version:i, source_hash, effective_at, observed_at, body:j, U(mapping_id,source_version))
quarantine(#issue_id, sync_id→sync_runs, external_id, reason, restricted_ref, resolved_at?)
documents(#document_id, contract_id→contracts, revision:i, sha256, uri, lineage_id→lineage, U(contract_id,revision))
clauses(#clause_id, document_id→documents, section, page:i, span_start:i, span_end:i, kind, fields:j, review_status, U(document_id,page,span_start))
obligations(#obligation_id, clause_id→clauses, owner_role, due_at, status, evidence_id?→evidence)
evidence(#evidence_id, lineage_id→lineage, clause_id?→clauses, snapshot_hash, captured_at)
signals(#signal_id, subject_type, subject_id, rule_version, as_of, dedupe_key, severity, status, U(dedupe_key,rule_version,as_of))
signal_evidence(#link_id, signal_id→signals, evidence_id→evidence, U(signal_id,evidence_id))
opportunities(#opportunity_id, contract_id?→contracts, owner_id→employees, kind, baseline_key, status, version:i, U(baseline_key,kind))
opportunity_signals(#link_id, opportunity_id→opportunities, signal_id→signals, U(opportunity_id,signal_id))
scenarios(#scenario_id, opportunity_id→opportunities, option_name, assumptions:j, cost_cents:i, currency, rule_version, as_of, U(opportunity_id,option_name,as_of,rule_version))
recommendations(#plan_id, opportunity_id→opportunities, run_id, revision:i, payload:j, plan_hash, policy_version, expires_at, status, U(opportunity_id,revision))
approvals(#approval_id, plan_id→recommendations, required_role, actor_id?→employees, decision, reason?, decided_at?, expires_at, plan_hash, U(plan_id,required_role))
actions(#action_id, plan_id→recommendations, tool, payload_hash, idempotency_key, expected_version:i, status, receipt_ref?, verified_at?, U(idempotency_key))
ledger_entries(#entry_id, opportunity_id→opportunities, action_id?→actions, previous_id?→ledger_entries, stage, kind, period, amount_cents:i?, quantity:i?, unit, currency?, baseline_ref, evidence_id→evidence, actor_id→employees, recorded_at, U(opportunity_id,kind,period,stage,baseline_ref))
audit_events(#event_id, request_id, run_id?, actor, event_type, object_type, object_id, before_hash?, after_hash?, policy_version, reason, occurred_at, previous_hash?, event_hash)
```

Validate polymorphic subjects, mappings and audit objects using the typed registry in the transaction. Service principals are allowed in audit. Actor IDs reference employee principals for human decisions. Blank approval actor/time only while pending or automatically expired. Ledger money requires currency, a nonfinancial measure requires quantity and unit. Corrections link the prior entry under a new revision of baseline_ref with an explicit reversal. Enforce one successor per chain and distinct certifier. Use conditional updates on version, immutable plan revisions, append-only ledger and audit with restricted writers. Index contracts(end_date), usage_history(license_id, snapshot_date), expenditure(period, contract_id), incidents(contract_id, resolved_date), risk_events(supplier_id, event_date), approvals(decision, expires_at), audit_events(run_id, occurred_at), ledger_entries(period, stage) and open signals(status,severity).

## checkpoints.db | Core LangGraph saver

Logical interface below. Bind physical DDL to the selected saver version in Phase 2. Do not create a competing checkpoint implementation.

```text
threads(#thread_id, run_id, scope_ref, created_at, expires_at, U(run_id))
checkpoints(#checkpoint_id, thread_id→threads, namespace, parent_id?→checkpoints, state:b, metadata:j, created_at, U(thread_id,namespace,checkpoint_id))
writes(#write_id, checkpoint_id→checkpoints, task_id, sequence:i, channel, value:b, U(checkpoint_id,task_id,sequence))
```

Index thread, namespace and descending creation time. Protect state and restrict resume to the original scope. Persist evidence references, never secrets. Recover from the last committed state, then check current approval and action versions.

## agentops.db | Core telemetry and evaluation writer

```text
runs(#run_id, trace_id, thread_id, workflow, graph_version, started_at, ended_at?, status, U(trace_id))
agent_runs(#agent_run_id, run_id→runs, agent, step:i, attempt:i, status, U(run_id,step,attempt,agent))
spans(#span_id, agent_run_id→agent_runs, parent_id?→spans, operation, checkpoint_ref?, started_at, ended_at?, status)
tool_calls(#call_id, span_id→spans, tool, args_hash, outcome, latency_ms:i, action_ref?)
llm_calls(#call_id, span_id→spans, model, prompt_version, input_tokens:i, output_tokens:i, cache_hit:i, response_hash)
golden_cases(#fixture_id, suite, case_id, revision, artifact_ref, checksum, U(suite,case_id,revision))
evaluations(#evaluation_id, run_id→runs, fixture_id→golden_cases, metric, evaluator_version, score_ppm:i, passed:i, U(run_id,fixture_id,metric,evaluator_version))
metrics(#metric_id, run_id→runs, name, value_scaled:i, scale:i, unit, sampled_at)
```

Index runs(workflow,started_at), evaluations(metric,passed), metrics(name,sampled_at). Across files run_id, checkpoint_ref, receipt_ref and action_ref are logical correlations checked by reconciliation. Never rely on cross-file atomicity. Telemetry stores sanitized measurements and references only.

## Entity relationships

```mermaid
erDiagram
  business_units ||--o{ departments : owns
  employees o|--o{ employees : manages
  vendors ||--o{ products : supplies
  vendors ||--o{ contracts : signs
  contracts ||--o{ contract_terms : specifies
  contracts ||--o{ renewals : schedules
  contracts ||--o{ quality_cases : scopes
  expenditure ||--o{ historical_opportunities : supports
  historical_opportunities ||--o{ historical_approvals : reviewed
  historical_opportunities ||--o{ historical_value_records : estimates
  historical_approvals o|--o{ historical_value_records : evidences
  products ||--o{ contracts : licenses
  contracts ||--o{ entitlements : grants
  entitlements ||--o{ assignments : allocates
  employees ||--o{ assignments : holds
  departments ||--o{ employees : employs
  assignments ||--o{ usage_history : measures
  products ||--o{ application_capabilities : maps
  capabilities ||--o{ application_capabilities : supports
  capabilities ||--o{ technology_requests : requested
  employees ||--o{ technology_requests : submits
  contracts ||--o{ expenditure : invoices
  departments ||--o{ expenditure : funds
  contracts ||--o{ sla_terms : defines
  sla_terms ||--o{ incidents : governs
  vendors ||--o{ risk_events : concerns
  contracts ||--o{ risk_events : exposes
  contracts ||--o{ documents : records
  documents ||--o{ clauses : contains
  clauses ||--o{ obligations : imposes
  lineage ||--o{ evidence : pins
  evidence ||--o{ signal_evidence : supports
  signals ||--o{ signal_evidence : cites
  signals ||--o{ opportunity_signals : triggers
  opportunities ||--o{ opportunity_signals : groups
  opportunities ||--o{ scenarios : compares
  opportunities ||--o{ recommendations : proposes
  recommendations ||--o{ approvals : requires
  recommendations ||--o{ actions : authorizes
  opportunities ||--o{ ledger_entries : tracks
  actions o|--o{ ledger_entries : substantiates
```

## value_position | shared read model

Grain is one contract per accounting month, including zero-activity months during the term. Generate the spine from contract coverage and reporting calendar. Resolve supplier via product. For each period end rank usage by snapshot_date within license, take the latest eligible row, apply freshness again, and left join from in-force assignments. Group by entitlement then contract. Sum purchases once per entitlement before joining usage. Separately group posted cents by contract and period, incidents by resolution month with applicable term, and deduplicated risk by contract and month with conflict flags. Aggregate capabilities as an ordered ID and weight collection per product. Left join only these unique summaries to the spine.

Expose contract_id, period, product_id, supplier_id, end_date, notice_due, purchased, assigned, active, inactive, unknown, protected_count, spend_cents, currency, incident_count, breach_count, eligible_credit_cents, risk_count, max_severity, conflict_flag, capabilities, evidence_refs, as_of and freshness. Missing measurements remain unknown. Separate department and capability drill-downs allocate each transaction exactly once by weight. Reconcile their sums to the base projection. Use a dated repository query over version history for prior knowledge cutoffs. Never sum seat stocks across months or add ledger stages together.
