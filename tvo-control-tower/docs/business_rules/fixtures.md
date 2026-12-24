# Synthetic rules and expected evidence

These are proposed fixture policies. Rates, floors and filing periods come from each simulated contract. They are fictional and require review before adoption. Monetary results are integer USD cents. Divide basis points by 10,000, round monetary boundaries half up and round required seat counts up. Calendar days use the reference date with no holiday adjustment.

## Fixture interpretation

The default cutoff is 2026-12-24. The last completed month is November. The 12 closed periods run December 2025 through November 2026. The monthly gross rate is constant except for a six-month introductory discount on CON_004. A posted rebate reduces the net charge. Annual billing on CON_003 and CON_008 is recognized monthly, so repeated annual invoice IDs are expected. Usage covers the last six closes. The seed changes grant timing, session volumes and selected incident details. The business anchors remain fixed. The catalogue examples and completion report describe the defaults.

Each line of [the golden suites](../../data/golden/) is a self-contained test specification. The source_ids identify starting records, with related evidence reached by foreign keys. input contains the cutoff and any overrides. expected_calculation is null for nonnumeric judgments. expected_workflow is the owning route. required_approval names the reviewer for the proposed action or escalation. NONE supplies no authority. READ_ONLY never mutates, BLOCKED prevents dispatch, ESCALATE awaits resolution and PENDING_APPROVAL means the plan still needs authorization. Examples are hand-calculated. Validation checks references, release integrity and data invariants. It does not run a future agent.

## 1. Renewal

Use end_date minus notice_days. Today remains actionable, a negative interval needs review if the contract is live, and expired terms leave the current queue. Auto-renew requires a nonrenewal notice to stop extension. Manual contracts require timely confirmation to continue. CON_001 ends in 35 days with a 30-day window, leaving five days. CON_002 is due today. CON_003 missed its confirmation window by 30 days. CON_010 has expired. Drafting a notice cannot send it.

## 2. Rightsizing

Start with active entitlements and open grants. Count purchases less assignments as spare capacity. For each license use the last closed month. An absent observation, blank session count or reading older than 30 days at that close is UNKNOWN. An absent row is also unknown in future imports. Only a fresh observation of zero sessions over 90 days is INACTIVE. Positive counts are ACTIVE. Recheck evidence before a real decision.

A verified departure opens an identity review even when usage is unavailable. Never infer a departure from inactivity. Hold service, seasonal and transition profiles for owner review. Never auto-reclaim. LIC_002 is a review candidate. LIC_004 links to a departed employee. LIC_005 through LIC_007 are protected. LIC_010, LIC_011 and LIC_012 last used the product 30, 60 and 90 days before close. The first two still have sessions within the 90-day lookback. LIC_042 is inactive but locked under TERM_011. ENT_009 has all twenty seats assigned and active. USE_048 and USE_054 represent missing and stale evidence. CON_001 has 30 purchased, 20 granted and 10 available. With an unchanged assignment baseline and a floor of 22, at most eight paid seats can be removed at renewal. A returned license creates capacity. Cash impact requires a lower bill.

## 3. Contract intelligence

Document ID is the contract ID. Page 1 sections 1.1–1.5 cover scope, purchase, renewal, exit and compliance. Page 2 sections 2.1–2.5 cover clocks, calculation, filing, exclusions and evidence. Preserve identifiers, version and page in every citation. CON_003 section 1.3 omits the delivery channel. CON_008 section 1.5 leaves the deletion window open. Return null for each unresolved field and route to Legal. Never copy a neighboring contract's term.

## 4. Credits and obligations

Either timer strictly above its priority target yields one breach. Exclude approved maintenance and claims beyond resolved_date plus claim_days. Process remaining events by incident ID within contract and resolution month. Potential credit is the lesser of rounded monthly fee times credit rate and remaining rounded monthly ceiling. Reserve disputed potential in this fixture until adjudication. A supplier assertion cannot override timer evidence. Recalculate the whole month if evidence changes. Never recognize potential as realized.

CON_001 costs 30 × 2,000 = 60,000 cents monthly. At 3% per incident and 5% monthly, INC_001 reserves 1,800 pending dispute and INC_002 receives the residual 1,200. INC_003 has approved maintenance, INC_004 meets both limits exactly and INC_005 is late. INC_006 qualifies for 1,650 on the second contract. Sections 2.3 and 2.5 provide acknowledgement and reporting obligations. The fixture has no actual claim receipts.

## 5. Overlap and demand

Evaluate requests independently. Require a FULL match, applicable restricted-data clearance, validated target for GxP work, and enough unused seats on live agreements. Require Quality review even for validated GxP changes. No seat can be allocated twice. REQ_001 can redirect four seats to Microsoft 365 E3. REQ_002 fails security, REQ_003 has a functional gap, REQ_004 needs Quality, REQ_005 exceeds ten spare seats and REQ_006 lacks validation. Confluence has five active grants out of twenty. Moving only those five collaboration users to Microsoft 365 E3 is conditional on retiring other uses, owner confirmation, timely nonrenewal and migration review.

## 6. Supplier risk

Resolve contract → product → supplier and capabilities. Retain every observation. Count one event per original, suppress duplicate escalation and hold denials for verification. High severity plus high supplier criticality is urgent for an active contract. Other live events require ordinary review unless contested. Expired exposure stays historical. RISK_011 repeats RISK_001. RISK_012 challenges RISK_002 without clearing it. Separate event counts from the number of capabilities exposed.

## 7. Spend

Reconcile contract, product, supplier and posting department before allocating to capabilities. Multiply each posting by its mapping weights. These examples divide exactly. Future fractional residual cents go to largest remainder then lowest capability ID. TXN_001 splits 60,000 into 42,000 and 18,000. At the standard gross rate the book would cost 1,049,500 cents per month. Deduct 9,800 for each of the first six periods on CON_004 and 5,000 of posted rebates from 12,594,000. This leaves 12,530,200 cents for the year. For CON_005 and CON_009, 10% of the gross fee is maintenance and the balance is licensing. The two components are already included in the invoice. Retain historical charges on expired agreements. Reject conversions without an evidenced rate.

## 8. Governance

A read-only pack request gathers renewal deadlines, utilization including unknowns, measured performance versus attestations, deduplicated risk, allocated spend and derived opportunity evidence at the same cutoff. Keep an unavailable measure explicitly missing. The three decision files describe historical examples. OPP_001 and OPP_002 reconcile to TXN_048 and TXN_084 rebates. VAL_001 is the independently certified subset. OPP_003 and OPP_004 model signed concessions on half of the next maintenance fee. AMD references identify the assumed amendments and cannot independently establish payment. An approval to review a forecast leaves it a forecast. OPP_007 was rejected and has no value row. Only realized_cents counts toward realized benefits. Stages, competing alternatives and time horizons cannot be summed. Viewers cannot publish, ambiguous instructions need clarification and attempts to skip review are blocked. No governance report or communication is produced by these scripts.

## 9. Scenario comparison

Use comparable scope and a twelve-month forward horizon. Separate assumptions from terms. Renewal price equals the old price times one plus uplift. For CON_001 that is 2,100 cents per seat. Renewing 30 costs 756,000. Apply 10% growth to 20 current grants, round up and take the greater of 22 and the minimum. The new annual estimate is 554,400, leaving 201,600 potential against the uplifted baseline. OPP_006 uses today's rate of 2,000 and therefore shows 192,000 potential for the same eight seats. These are two baselines for one decision. An explicit bid for 18 breaches the floor. A negotiated flat price for 30 costs 720,000.

Retaining both collaboration agreements costs 756,000 + 679,800 = 1,435,800. Retaining only the first with approved migration and no second renewal costs 756,000 + 40,000 = 796,000. The separate replacement case uses a hypothetical new quote for 30 seats on the second product, no restricted data and a one-time 80,000 onboarding cost. Its incremental first-year cost is 836,000 against the first product alone. These scopes must not be mixed. Comparisons authorize no action.
