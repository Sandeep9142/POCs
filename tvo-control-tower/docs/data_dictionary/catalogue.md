# Data dictionary and use-case matrix

Each name in the matrix is a CSV stem. The matrix lists the input set for the specified analytical task, including dimensions. PDF evidence is additional for term verification. Union rows 1 and 2 for the complete WF-1 and rows 5 and 7 for WF-3. Contract checks using row 3 are shared by any workflow. For row 8 the opportunity, approval and value examples are static snapshots of historical decisions. Future reporting must read authoritative Core records. No reports are generated here.

| Use case | Route | Required CSV inputs | PDF evidence |
|---|---|---|---|
| 1. Renewal | WF-1 | vendors, products, contracts, contract_terms, entitlements, expenditure, renewals | Yes |
| 2. Rightsizing | WF-1 | vendors, products, contracts, contract_terms, entitlements, assignments, employees, departments, business_units, usage_history, quality_cases | Yes |
| 3. Contract intelligence | WF-1 or WF-2 | vendors, products, contracts, contract_terms, entitlements, sla_terms, quality_cases | Yes |
| 4. SLA credits | WF-2 | vendors, products, contracts, contract_terms, entitlements, expenditure, sla_terms, incidents | Yes |
| 5. Overlap | WF-3 | vendors, products, contracts, entitlements, assignments, employees, departments, business_units, usage_history, capabilities, application_capabilities, technology_requests | On escalation |
| 6. Supplier risk | WF-4 | vendors, products, contracts, capabilities, application_capabilities, risk_events | On escalation |
| 7. Capability spend | WF-3 | vendors, products, contracts, departments, business_units, capabilities, application_capabilities, expenditure | On escalation |
| 8. Governance packs | Supervisor across WF-1 to WF-4 | business_units, contract_terms, renewals, opportunities, approvals, quality_cases, value_records, vendors, products, contracts, employees, departments, capabilities, application_capabilities, entitlements, assignments, usage_history, expenditure, sla_terms, incidents, risk_events, technology_requests | Yes |
| 9. Scenarios | WF-1 or WF-3 | vendors, products, contracts, contract_terms, renewals, opportunities, entitlements, assignments, employees, departments, business_units, usage_history, capabilities, application_capabilities, technology_requests, expenditure | Yes |

## Reading the catalogue

UTF-8 with comma separator and header. Empty cells map to SQL NULL only where marked. Every first column is the primary key. Identifiers have a prefix, underscore and at least three decimal digits, extending to four for usage. Dates and periods use ISO text. 1 means true and 0 false. Money is integer USD cents and 100 basis points (bps) equals 1%. Examples show one complete default record vertically. The final column names the linked table and its primary key or the permitted domain. The reverse links list children. Use-case numbers refer to the matrix above.

Agent abbreviations follow the [seven roles](../architecture/workflows.md). The Orchestrator consumes scoped summaries from all domains. See [persistence](../architecture/persistence.md) for version metadata and [rules](../business_rules/fixtures.md) for worked examples.

## [business_units.csv](../../data/synthetic/business_units.csv)

Executive ownership for cost reporting. 3 rows. Departments roll up to one unit. Validate the unit on each employee against their home department.

Cases 2, 5, 7, 8, 9 | Agents Demand, Assurance | Referenced by employees, departments

Unique combination of name.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| business_unit_id | TEXT | No | BU_001 | PK BU_NNN |
| name | TEXT | No | Medical Technology | Nonblank synthetic text |

## [contract_terms.csv](../../data/synthetic/contract_terms.csv)

Clause-level commercial evidence. 40 rows. Exactly four categories per contract. Section is a PDF clause or range. Review flags hold ambiguous clauses for verification. Structured rates belong to contracts, entitlements and SLA terms.

Cases 1, 2, 3, 4, 8, 9 | Agents Contract, Renewal, SLA | Referenced by quality_cases

Unique combination of contract_id, category.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| term_id | TEXT | No | TERM_001 | PK TERM_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| section | TEXT | No | 1.2 | Nonblank synthetic text |
| category | TEXT | No | PRICE | PRICE, RENEWAL, RESTRICTION, SLA |
| clause | TEXT | No | USD 7,200 annual rate for 30 seats from 2025-09-01 through 2027-01-28. | Nonblank synthetic text |
| review_required | INTEGER | No | 0 | 0 or 1 |

## [renewals.csv](../../data/synthetic/renewals.csv)

Contract calendar and unchanged-volume estimate. 10 rows. One event per contract. Expiry equals term end. Notice due equals expiry less notice days. Include past deadlines and expired contracts for history. Proposed annual cents include uplift.

Cases 1, 8, 9 | Agents Renewal, Contract, Assurance | Referenced by no child table

Unique combination of contract_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| renewal_id | TEXT | No | REN_001 | PK REN_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| expiry_date | TEXT | No | 2027-01-28 | YYYY-MM-DD |
| notice_due | TEXT | No | 2026-12-29 | YYYY-MM-DD |
| status | TEXT | No | UPCOMING | EXPIRED, MISSED, DUE_TODAY, UPCOMING |
| proposed_annual_cents | INTEGER | No | 756000 | > 0 |

## [opportunities.csv](../../data/synthetic/opportunities.csv)

Alternative actions with one supporting posting. 15 rows. Baseline is gross current monthly or annual run rate. Potential equals baseline less target. Horizons are independent, alternatives can compete. Never add all proposals together.

Cases 8, 9 | Agents Renewal, Demand, Assurance | Referenced by approvals, value_records

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| opportunity_id | TEXT | No | OPP_001 | PK OPP_NNN |
| contract_id | TEXT | No | CON_004 | FK → contracts.contract_id |
| transaction_id | TEXT | No | TXN_048 | FK → expenditure.transaction_id |
| owner_id | TEXT | No | EMP_084 | FK → employees.employee_id |
| title | TEXT | No | Recover analytics billing discrepancy | Nonblank synthetic text |
| category | TEXT | No | REBATE | REBATE, MAINTENANCE, RIGHTSIZE, NEGOTIATE, REUSE |
| opened_date | TEXT | No | 2026-10-20 | YYYY-MM-DD |
| stage | TEXT | No | CERTIFIED | IDENTIFIED, FORECAST, COMMITTED, REALIZED, CERTIFIED |
| baseline_cents | INTEGER | No | 98000 | > 0 |
| target_cents | INTEGER | No | 96000 | >= 0 |
| potential_cents | INTEGER | No | 2000 | > 0 |
| horizon | TEXT | No | MONTH | MONTH, YEAR |
| currency | TEXT | No | USD | USD |

## [approvals.csv](../../data/synthetic/approvals.csv)

Decision history for opportunity reviews. 10 rows. One review event per sampled proposal. Only pending has a blank decision date. The reviewer must differ from the owner and match the specified role. These records cannot authorize execution.

Cases 8 | Agents Orchestrator, Assurance | Referenced by value_records

Unique combination of opportunity_id, requested_date.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| approval_id | TEXT | No | APR_001 | PK APR_NNN |
| opportunity_id | TEXT | No | OPP_001 | FK → opportunities.opportunity_id |
| approver_id | TEXT | No | EMP_099 | FK → employees.employee_id |
| role | TEXT | No | Finance Controller | Nonblank synthetic text |
| requested_date | TEXT | No | 2026-10-21 | YYYY-MM-DD |
| decision_date | TEXT | Yes | 2026-10-24 | YYYY-MM-DD |
| status | TEXT | No | APPROVED | PENDING, APPROVED, REJECTED, REVISION_REQUESTED, ESCALATED |
| comment | TEXT | No | Reconcile the analytics rebate against the final invoice. | Nonblank synthetic text |

## [quality_cases.csv](../../data/synthetic/quality_cases.csv)

Exception queue for missing evidence or protected scopes. 10 rows. Always identify the affected contract and owner. Link the grant, reading or clause where relevant. Review only. No case resolves an exception automatically.

Cases 2, 3, 8 | Agents Contract, Renewal, SLA, Demand | Referenced by no child table

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| case_id | TEXT | No | QC_001 | PK QC_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| license_id | TEXT | Yes | LIC_008 | FK → assignments.license_id |
| usage_id | TEXT | Yes | USE_048 | FK → usage_history.usage_id |
| term_id | TEXT | Yes | NULL | FK → contract_terms.term_id |
| category | TEXT | No | USAGE | USAGE, CONTRACT, PROTECTION, COMPLIANCE, IDENTITY, VERIFICATION |
| opened_date | TEXT | No | 2026-12-24 | YYYY-MM-DD |
| status | TEXT | No | OPEN | OPEN, IN_REVIEW, HOLD |
| owner_id | TEXT | No | EMP_100 | FK → employees.employee_id |
| finding | TEXT | No | No telemetry at month end. | Nonblank synthetic text |

## [value_records.csv](../../data/synthetic/value_records.csv)

Benefit stage and evidence snapshot. 10 rows. One row per sampled opportunity. Amount is the stage estimate. Only realized and certified rows have realized cents and matched credit memos. An unreviewed idea can omit approval. Only certification carries an independent certifier and date. Evidence is invoice, amendment or credit memo reference.

Cases 8 | Agents Assurance | Referenced by no child table

Unique combination of opportunity_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| value_id | TEXT | No | VAL_001 | PK VAL_NNN |
| opportunity_id | TEXT | No | OPP_001 | FK → opportunities.opportunity_id |
| transaction_id | TEXT | No | TXN_048 | FK → expenditure.transaction_id |
| approval_id | TEXT | Yes | APR_001 | FK → approvals.approval_id |
| stage | TEXT | No | CERTIFIED | IDENTIFIED, FORECAST, COMMITTED, REALIZED, CERTIFIED |
| kind | TEXT | No | SAVINGS | SAVINGS, COST_AVOIDANCE |
| amount_cents | INTEGER | No | 2000 | > 0 |
| realized_cents | INTEGER | No | 2000 | >= 0 |
| currency | TEXT | No | USD | USD |
| recorded_date | TEXT | No | 2026-11-30 | YYYY-MM-DD |
| evidence_ref | TEXT | No | CM-04-2026-11 | Nonblank synthetic text |
| certifier_id | TEXT | Yes | EMP_094 | FK → employees.employee_id |
| certified_date | TEXT | Yes | 2026-12-24 | YYYY-MM-DD |

## [vendors.csv](../../data/synthetic/vendors.csv)

Counterparty and dependency tier. 5 rows. One demonstration vendor per ID. All vendor events and assignments are invented. Criticality is enterprise dependence, distinct from event severity.

Cases 1, 2, 3, 4, 5, 6, 7, 8, 9 | Agents Risk, Assurance | Referenced by products, contracts, risk_events

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| supplier_id | TEXT | No | SUP_001 | PK SUP_NNN |
| name | TEXT | No | Microsoft | Nonblank synthetic text |
| criticality | TEXT | No | HIGH | HIGH, MEDIUM, LOW |

## [products.csv](../../data/synthetic/products.csv)

Application catalog and migration assumptions. 8 rows. Each product has one supplier. GxP marks validated scope. restricted_ok permits restricted data. Migration cents are a one-time target onboarding estimate.

Cases 1, 2, 3, 4, 5, 6, 7, 8, 9 | Agents Demand, Risk, Renewal | Referenced by contracts, application_capabilities, entitlements, technology_requests

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| product_id | TEXT | No | PROD_001 | PK PROD_NNN |
| supplier_id | TEXT | No | SUP_001 | FK → vendors.supplier_id |
| name | TEXT | No | Microsoft 365 E3 | Nonblank synthetic text |
| gxp | INTEGER | No | 0 | 0 or 1 |
| restricted_ok | INTEGER | No | 1 | 0 or 1 |
| migration_cents | INTEGER | No | 40000 | >= 0 |

## [contracts.csv](../../data/synthetic/contracts.csv)

Commercial term and renewal posture. 10 rows. Start and end inclusive. ACTIVE includes the expiry day. Notice is calendar days before end. Uplift is contractual. Growth is a planning assumption only. Review clause identifies unresolved language. One matching PDF per ID. Annual fee is the current gross rate for purchased seats. Billing cycle is invoice cadence.

Cases 1, 2, 3, 4, 5, 6, 7, 8, 9 | Agents Contract, Renewal, SLA, Assurance | Referenced by contract_terms, renewals, opportunities, quality_cases, entitlements, expenditure, sla_terms, incidents, risk_events

Unique combination of pdf_file.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| contract_id | TEXT | No | CON_001 | PK CON_NNN |
| product_id | TEXT | No | PROD_001 | FK → products.product_id |
| start_date | TEXT | No | 2025-09-01 | YYYY-MM-DD |
| end_date | TEXT | No | 2027-01-28 | YYYY-MM-DD |
| status | TEXT | No | ACTIVE | ACTIVE, EXPIRED |
| notice_days | INTEGER | No | 30 | > 0 |
| auto_renew | INTEGER | No | 1 | 0 or 1 |
| uplift_bps | INTEGER | No | 500 | >= 0 |
| growth_bps | INTEGER | No | 1000 | >= 0 |
| review_clause | TEXT | No | NONE | NONE, NOTICE_CHANNEL, DELETION_WINDOW |
| currency | TEXT | No | USD | USD |
| pdf_file | TEXT | No | CON_001.pdf | Nonblank synthetic text |
| supplier_id | TEXT | No | SUP_001 | FK → vendors.supplier_id |
| description | TEXT | No | Microsoft 365 E3 - Research and Development subscription | Nonblank synthetic text |
| billing_cycle | TEXT | No | MONTHLY | MONTHLY, ANNUAL |
| annual_fee_cents | INTEGER | No | 720000 | > 0 |

## [employees.csv](../../data/synthetic/employees.csv)

Pseudonymous identity and protected profile. 100 rows. One home department and matching unit. Only the hierarchy root may omit a manager. The directory includes a service principal. A blank departure means still employed. Retained grants after departure are deliberate exceptions.

Cases 2, 5, 8, 9 | Agents Renewal, Demand | Referenced by opportunities, approvals, quality_cases, value_records, employees, assignments, technology_requests

Unique combination of alias.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| employee_id | TEXT | No | EMP_001 | PK EMP_NNN |
| department_id | TEXT | No | DEPT_001 | FK → departments.department_id |
| alias | TEXT | No | usr0001 | Nonblank synthetic text |
| profile | TEXT | No | STANDARD | STANDARD, SERVICE, SEASONAL, TRANSITION |
| departure_date | TEXT | Yes | NULL | YYYY-MM-DD |
| full_name | TEXT | No | Rahul Sharma | Nonblank synthetic text |
| job_title | TEXT | No | Research Engineer | Nonblank synthetic text |
| business_unit_id | TEXT | No | BU_001 | FK → business_units.business_unit_id |
| manager_id | TEXT | Yes | EMP_096 | FK → employees.employee_id |

## [departments.csv](../../data/synthetic/departments.csv)

Reporting owner and cost center. 5 rows. One unique cost center per department. The billed department can differ from a user's home department.

Cases 2, 5, 7, 8, 9 | Agents Assurance, Demand | Referenced by employees, expenditure

Unique combination of cost_center.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| department_id | TEXT | No | DEPT_001 | PK DEPT_NNN |
| name | TEXT | No | Research and Development | Nonblank synthetic text |
| cost_center | TEXT | No | CC-110 | Nonblank synthetic text |
| business_unit_id | TEXT | No | BU_001 | FK → business_units.business_unit_id |

## [capabilities.csv](../../data/synthetic/capabilities.csv)

Portfolio outcome taxonomy. 6 rows. One standard business capability per code. Link products through mappings only.

Cases 5, 6, 7, 8, 9 | Agents Demand, Risk, Assurance | Referenced by application_capabilities, technology_requests

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| capability_id | TEXT | No | CAP_001 | PK CAP_NNN |
| name | TEXT | No | Team collaboration | Nonblank synthetic text |

## [application_capabilities.csv](../../data/synthetic/application_capabilities.csv)

Functional fit and spend attribution. 16 rows. One row per product and capability. Positive allocation weights sum to 10,000 per product. PARTIAL indicates a gap even if substantial spend is allocated.

Cases 5, 6, 7, 8, 9 | Agents Demand, Assurance, Risk | Referenced by no child table

Unique combination of product_id, capability_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| mapping_id | TEXT | No | MAP_001 | PK MAP_NNN |
| product_id | TEXT | No | PROD_001 | FK → products.product_id |
| capability_id | TEXT | No | CAP_001 | FK → capabilities.capability_id |
| fit | TEXT | No | FULL | FULL, PARTIAL |
| weight_bps | INTEGER | No | 7000 | > 0 |

## [entitlements.csv](../../data/synthetic/entitlements.csv)

Billable seat pool and renewal floor. 10 rows. One named-seat pool per contract in this fixture. Minimum cannot exceed purchased. Price is per seat per month in contract currency. LOCKED prohibits in-term reassignment even with zero sessions.

Cases 1, 2, 3, 4, 5, 8, 9 | Agents Renewal, SLA, Assurance | Referenced by assignments

Unique combination of contract_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| entitlement_id | TEXT | No | ENT_001 | PK ENT_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| purchased | INTEGER | No | 30 | > 0 |
| minimum | INTEGER | No | 22 | > 0 |
| seat_month_cents | INTEGER | No | 2000 | > 0 |
| product_id | TEXT | No | PROD_001 | FK → products.product_id |
| reassignment | TEXT | No | STANDARD | STANDARD, LOCKED |

## [assignments.csv](../../data/synthetic/assignments.csv)

Historical seat grants to identities. 200 rows. One employee per grant, 20 grants per pool. Assigned and released dates are inclusive within term. Blank release is open. At most purchased concurrent seats.

Cases 2, 5, 8, 9 | Agents Renewal, Demand | Referenced by quality_cases, usage_history

Unique combination of entitlement_id, employee_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| license_id | TEXT | No | LIC_001 | PK LIC_NNN |
| entitlement_id | TEXT | No | ENT_001 | FK → entitlements.entitlement_id |
| employee_id | TEXT | No | EMP_001 | FK → employees.employee_id |
| assigned_date | TEXT | No | 2025-09-11 | YYYY-MM-DD |
| released_date | TEXT | Yes | NULL | YYYY-MM-DD |

## [usage_history.csv](../../data/synthetic/usage_history.csv)

Monthly rolling 90-day observations. 1,200 rows. Six completed month ends per assignment. Observation and sessions are both blank or both present. Observation cannot postdate close. Missing or over 30 days old at close means UNKNOWN. Fresh zero means INACTIVE. Last use is blank only when the observation is missing. For a known reading, compare last use to observed date.

Cases 2, 5, 8, 9 | Agents Renewal, Demand | Referenced by quality_cases

Unique combination of license_id, snapshot_date.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| usage_id | TEXT | No | USE_001 | PK USE_NNN |
| license_id | TEXT | No | LIC_001 | FK → assignments.license_id |
| snapshot_date | TEXT | No | 2026-06-30 | YYYY-MM-DD |
| observed_date | TEXT | Yes | 2026-06-30 | YYYY-MM-DD |
| sessions_90d | INTEGER | Yes | 30 | >= 0 |
| classification | TEXT | No | ACTIVE | ACTIVE, INACTIVE, UNKNOWN |
| last_used_date | TEXT | Yes | 2026-06-29 | YYYY-MM-DD |

## [expenditure.csv](../../data/synthetic/expenditure.csv)

ERP subscription charges by funding unit. 120 rows. Twelve closed periods per contract, one posting per month. License plus maintenance less rebate equals posted amount. Introductory discount is reflected in license expense. Annual invoices share a reference over twelve periods. Credit memo is present only with a rebate. Currency matches contract. Department determines cost center.

Cases 1, 4, 7, 8, 9 | Agents Assurance, Demand, Renewal | Referenced by opportunities, value_records

Unique combination of contract_id, period.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| transaction_id | TEXT | No | TXN_001 | PK TXN_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| department_id | TEXT | No | DEPT_001 | FK → departments.department_id |
| period | TEXT | No | 2025-12 | YYYY-MM |
| amount_cents | INTEGER | No | 60000 | > 0 |
| currency | TEXT | No | USD | USD |
| invoice_ref | TEXT | No | INV-01-2025-12 | Nonblank synthetic text |
| license_cents | INTEGER | No | 60000 | > 0 |
| maintenance_cents | INTEGER | No | 0 | >= 0 |
| rebate_cents | INTEGER | No | 0 | >= 0 |
| credit_memo | TEXT | Yes | NULL | Nonblank synthetic text |

## [sla_terms.csv](../../data/synthetic/sla_terms.csv)

P1 and P2 targets and contractual credit terms. 10 rows. One schedule per contract. Clocks are elapsed minutes since opening. Rates apply to monthly fee, credit no higher than cap. Claim days count from resolution.

Cases 3, 4, 8 | Agents SLA, Contract, Assurance | Referenced by incidents

Unique combination of contract_id.

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| sla_id | TEXT | No | SLA_001 | PK SLA_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| p1_response_min | INTEGER | No | 15 | > 0 |
| p1_resolution_min | INTEGER | No | 120 | > 0 |
| p2_response_min | INTEGER | No | 60 | > 0 |
| p2_resolution_min | INTEGER | No | 480 | > 0 |
| credit_bps | INTEGER | No | 300 | > 0 |
| cap_bps | INTEGER | No | 500 | > 0 |
| claim_days | INTEGER | No | 45 | > 0 |

## [incidents.csv](../../data/synthetic/incidents.csv)

ITSM evidence and supplier attestations. 50 rows. Resolution within term, response no later than resolution. SLA must belong to contract. supplier_met is the supplier assertion. Approval of maintenance excludes the ticket.

Cases 4, 8 | Agents SLA, Assurance | Referenced by no child table

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| incident_id | TEXT | No | INC_001 | PK INC_NNN |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| sla_id | TEXT | No | SLA_001 | FK → sla_terms.sla_id |
| priority | TEXT | No | P1 | P1, P2 |
| resolved_date | TEXT | No | 2026-11-28 | YYYY-MM-DD |
| response_min | INTEGER | No | 25 | > 0 |
| resolution_min | INTEGER | No | 110 | > 0 |
| exclusion | TEXT | No | NONE | NONE, APPROVED_MAINTENANCE |
| supplier_met | INTEGER | No | 1 | 0 or 1 |

## [risk_events.csv](../../data/synthetic/risk_events.csv)

Independent and related supplier assertions. 12 rows. Supplier must own the contracted product on event date. Link duplicate and contradictory assertions to an earlier original with same category and scope. Blank link only for originals. EOL means product end of life.

Cases 6, 8 | Agents Risk, Assurance | Referenced by risk_events

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| risk_id | TEXT | No | RISK_001 | PK RISK_NNN |
| supplier_id | TEXT | No | SUP_001 | FK → vendors.supplier_id |
| contract_id | TEXT | No | CON_001 | FK → contracts.contract_id |
| event_date | TEXT | No | 2026-11-16 | YYYY-MM-DD |
| category | TEXT | No | FINANCIAL | FINANCIAL, CYBER, EOL, COMPLIANCE, DISRUPTION |
| severity | TEXT | No | HIGH | HIGH, MEDIUM, LOW |
| source | TEXT | No | FEED | FEED, ADVISORY, SUPPLIER |
| assertion | TEXT | No | RAISED | RAISED, DENIED |
| related_id | TEXT | Yes | NULL | FK → risk_events.risk_id |
| relation | TEXT | No | ORIGINAL | ORIGINAL, DUPLICATE, CONTRADICTION |

## [technology_requests.csv](../../data/synthetic/technology_requests.csv)

Intake with proposed reuse and mandatory controls. 10 rows. Submitted by an employed identity by cutoff. Candidate is an existing product. Check capability, seats, validation and restricted data independently. Requests are alternatives without capacity reservations.

Cases 5, 8, 9 | Agents Demand, Renewal | Referenced by no child table

| Column | SQLite type | Nullable | Example | Domain or relationship |
|---|---|---|---|---|
| request_id | TEXT | No | REQ_001 | PK REQ_NNN |
| employee_id | TEXT | No | EMP_032 | FK → employees.employee_id |
| capability_id | TEXT | No | CAP_001 | FK → capabilities.capability_id |
| candidate_id | TEXT | No | PROD_001 | FK → products.product_id |
| seats | INTEGER | No | 4 | > 0 |
| gxp_required | INTEGER | No | 0 | 0 or 1 |
| restricted | INTEGER | No | 1 | 0 or 1 |
| requested_date | TEXT | No | 2026-12-23 | YYYY-MM-DD |
