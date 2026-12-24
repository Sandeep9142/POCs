# Phase 1 completion report | enterprise data

The default release contains **1,756 rows across the 16 requested CSVs**. Six pre-existing evidence tables add 104 rows. The full set contains 1,860 rows, 10 two-page contracts and 48 golden cases. All tests here concern synthetic files. No business action ran.

## Inventory and keys

The [field catalogue](data_dictionary/catalogue.md) gives all columns, domains, nullable fields, relationships, complete examples and workflow mappings. ID prefixes and existing column names were preserved, including supplier_id for vendor and license_id for assignment. Each file has one primary key. The final column lists its direct parent files.

| File | Rows | Purpose | Primary key | Parent files |
|---|---:|---|---|---|
| vendors.csv | 5 | Supplier dependency tiers | supplier_id | None |
| products.csv | 8 | Catalog, controls and migration cost | product_id | vendors |
| business_units.csv | 3 | Executive organization | business_unit_id | None |
| departments.csv | 5 | Functions and cost centers | department_id | business_units |
| employees.csv | 100 | People, service identity, managers and departure | employee_id | departments, business_units, employees |
| contracts.csv | 10 | Subscription agreements and current annual rate | contract_id | vendors, products |
| contract_terms.csv | 40 | Price, renewal, restriction and SLA clauses | term_id | contracts |
| entitlements.csv | 10 | Seats, minimum, price and transfer restriction | entitlement_id | contracts, products |
| assignments.csv | 200 | Grant and release history | license_id | entitlements, employees |
| usage_history.csv | 1,200 | Monthly observations and last use | usage_id | assignments |
| expenditure.csv | 120 | Monthly expense, maintenance and credits | transaction_id | contracts, departments |
| renewals.csv | 10 | Deadlines and proposed annual amount | renewal_id | contracts |
| opportunities.csv | 15 | Baseline, target, category and potential | opportunity_id | contracts, expenditure, employees |
| approvals.csv | 10 | Review decisions, roles and comments | approval_id | opportunities, employees |
| quality_cases.csv | 10 | Data gaps, protected grants and manual checks | case_id | contracts, assignments, usage_history, contract_terms, employees |
| value_records.csv | 10 | Stage, recognition and financial evidence | value_id | opportunities, expenditure, approvals, employees |

The second brief specified a different inventory after the original files were generated. Four common files gained fields. Five names changed to match that brief without duplicating data. The mappings are suppliers → vendors, software_products → products, license_assignments → assignments, usage_snapshots → usage_history and spend_transactions → expenditure. Seven new tables cover business units, terms, renewals, opportunities, approvals, quality and value. There was no earlier quality_cases schema in the workspace. Its proposed minimum shape ties each issue to a contract and owner, with optional grant, reading or clause references.

## Coverage and gaps

The 16 files support the commercial, identity, usage, review and benefit portions. They cannot independently establish every planned outcome. The following existing tables supply the smallest additional relationships needed by the original brief.

| Evidence retained | Rows | What is missing from the sixteen alone |
|---|---:|---|
| capabilities.csv | 6 | Common outcome vocabulary |
| application_capabilities.csv | 16 | Many-to-many functional coverage and allocation weights |
| technology_requests.csv | 10 | Requester demand, seat requirements and controls |
| sla_terms.csv | 10 | Machine-readable targets, rates, caps and windows |
| incidents.csv | 50 | Actual timers, exclusions and supplier assertions |
| risk_events.csv | 12 | Dated supplier observations, duplicate links and contested assertions |

Together they provide evidence for the nine use cases. Golden suites cover renewal (4), rightsizing (9), contract extraction (4), SLA recovery (6), overlap (7), risk (4), capability spend (3), governance routing (4) and scenarios (7). See the [matrix and agent mapping](data_dictionary/catalogue.md) and [case calculations](business_rules/fixtures.md).

- **Renewals and usage** include terms ending in 15, 35, 60, 90 and 180 days, an expired agreement, a notice due today and a missed confirmation. There are 200 grant records, including 20 released on expiry. ENT_009 is fully allocated and active. Other pools include protected, idle, locked and unassigned capacity. At the last close, LIC_010 through LIC_012 illustrate 30, 60 and 90 days since use. Missing and stale readings remain UNKNOWN.
- **Contracts and demand** include ambiguous delivery and deletion terms, duplicate collaboration demand across functions, usable spare capacity and security, functionality and GxP holds. Supplier, product and restriction examples follow the newer request for recognizable names. All depicted business events are invented.
- **Finance and governance** include five approved reviews, two pending and one each rejected, revision requested and escalated. An approved forecast is still a forecast. Only two posted credit memos support realized benefits. The USD 50 realized total includes USD 20 certified. The two committed concessions total USD 108 and remain outside realized benefits. The 12-period book reconciles from USD 125,940 at standard rates less USD 588 of introductory pricing and USD 50 of rebates to **USD 125,302 net**. Maintenance is part of gross cost. No real savings are claimed.

## Verification

The [CSV report](../data/csv_validation_report.json) records 35 passing check groups and zero errors. The [combined report](../data/validation_report.json) records 47 passing groups and zero errors. Five expected review flags cover telemetry, a departed identity with open grants, incomplete clauses, related risk assertions and disputed performance. Individual quality cases are business records, separate from the five report messages.

A separate temporary rebuild matched all 43 generated files byte for byte on Python 3.13. Alternate runs passed for 2028-02-29 with seed 8102, 2027-01-31 with seed 321 and 2027-03-01 with seed 300. A test during development exposed impossible incident timer ordering. The corrected generator constrains resolution after response. Twelve isolated corruption checks rejected a bad usage classification, wrong charge, orphan, duplicate ID, invalid commitment, broken golden reference, unauthorized benefit, wrong credit amount, incorrect deadline, mismatched unit, mismatched quality evidence and swapped PDF. All 20 PDF pages rendered and sample layouts were examined. PDF validation compares extracted text and required markers against the renderer. It is not an independent legal review.

## Architecture, files and limits

The [platform](architecture/platform.md) routes four workflows through one governed Core. The [persistence design](architecture/persistence.md) separates simulated sources, canonical records, graph checkpoints and telemetry. Imported approval and value snapshots are historical evidence only. The [agent design](architecture/workflows.md) reserves deterministic calculation, policy checks and human authorization for later implementation. The explicit five-state ledger in the first brief includes FORECAST, which the supplied diagram abbreviates. The complete blueprint and pages 2–6 of the prototype pack were not available for comparison. Role thresholds, retention controls, review schema and service contracts are proposals.

```text
tvo-control-tower/
  apps/{api,web,mock_systems,mcp_server}      four planned processes
  agents/{graphs,runtime}                     future supervisor and execution
  core/{domain,services,repositories,schemas}  business and persistence boundaries
  connectors/  rules/                         adapters and deterministic tools
  intelligence/{document_processing,contract_extraction,chunking,embeddings,
                retrieval,reranking,forecasting,scenario_modelling}
  llm/prompts/  guardrails/                   model boundary and policy
  ledger/  audit/  agentops/  scheduler/       assurance, traces and scheduling
  db/{models,migrations,views}                future persistence
  data/{synthetic,contracts,golden}           generated records and evidence
  data/{ai_cache,databases,quarantine}        unused runtime locations
  data/{csv_validation_report,validation_report}.json
  scripts/{generate_data,generate_contracts,generate_golden_cases,validate_data}.py
  tests/{unit,integration,workflows,security,evaluation}
  docs/architecture/{platform,persistence,workflows}.md
  docs/data_dictionary/catalogue.md  docs/business_rules/fixtures.md
  docs/phase-1-report.md  docs/{api,runbooks,adr}
  infra/                                      later deployment assets
  .env.example  .gitignore  pyproject.toml  requirements.txt  README.md
```

Only the four scripts contain implementation. Reserved directories use .gitkeep. The two PDF dependencies are isolated from future services. [Setup and all regeneration commands](../README.md) include CSV-only and complete runs.

```powershell
python scripts/generate_data.py
python scripts/validate_data.py --csv-only
```

## Readiness before Phase 2

- [x] Schemas, sample records, source relationships, golden fixtures and reproducibility checked.
- [x] No application service, database initialization, workflow or external integration started.
- [ ] Compare the design with the full reference documents and confirm authority limits, retention, quality-case fields and operating calendar.
- [ ] Agree source ownership and import mapping. For real evidence add immutable source revisions, plan and policy hashes per approval, amendment documents, settled invoice references, credit claim receipts and full stage history. The current value rows are snapshots and cannot prove those events independently.
- [ ] Obtain explicit Phase 2 authorization before implementation.
