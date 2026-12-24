"""Hand-calculated expectations for the fixed fictional portfolio."""

import json
from typing import Any
from generate_data import AS_OF, DAY, GOLD, month_end

SUITES = (
    "renewal",
    "rightsize",
    "contract_extraction",
    "sla_credit",
    "overlap",
    "supplier_risk",
    "spend",
    "routing",
    "scenario",
)


def cases() -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {s: [] for s in SUITES}

    def case(
        suite: str,
        description: str,
        refs: str,
        expected: dict[str, Any],
        calculation: str | None = None,
        workflow: str = "WF-1",
        approval: str = "NONE",
        outcome: str = "READ_ONLY",
        **inputs: Any,
    ) -> None:
        result[suite].append(
            {
                "case_id": f"{suite.upper()}_{len(result[suite])+1:03d}",
                "description": description,
                "source_ids": refs.split(),
                "input": {"as_of": AS_OF.isoformat(), **inputs},
                "expected_output": expected,
                "expected_calculation": calculation,
                "expected_workflow": workflow,
                "required_approval": approval,
                "outcome": outcome,
            }
        )

    case(
        "renewal",
        "Automatic extension is approaching",
        "CON_001",
        {"notice_due": str(AS_OF + 5 * DAY), "days_left": 5, "auto_renew": True},
        "35 - 30 = 5",
        approval="PROCUREMENT",
        outcome="PENDING_APPROVAL",
        intent="draft_notice",
    )
    case(
        "renewal",
        "Deadline is inclusive today",
        "CON_002",
        {"days_left": 0, "priority": "TODAY"},
        "60 - 60 = 0",
    )
    case(
        "renewal",
        "Confirmation window missed",
        "CON_003",
        {"days_left": -30, "auto_renew": False},
        "15 - 45 = -30",
        approval="LEGAL",
        outcome="ESCALATE",
    )
    case(
        "renewal",
        "Exclude lapsed term",
        "CON_010",
        {"eligible": False},
        outcome="BLOCKED",
    )

    case(
        "rightsize",
        "Fresh positive activity",
        "LIC_001 USE_006",
        {"classification": "ACTIVE", "reclaim": False},
        outcome="BLOCKED",
    )
    case(
        "rightsize",
        "Current employee with no sessions",
        "LIC_002 USE_012 EMP_002",
        {"classification": "INACTIVE", "candidate": True},
        "0 sessions in 90 days",
        approval="ASSET_OWNER",
        outcome="PENDING_APPROVAL",
    )
    case(
        "rightsize",
        "Former employee with a live grant",
        "LIC_004 EMP_004",
        {"reason": "LEAVER"},
        approval="ASSET_OWNER",
        outcome="PENDING_APPROVAL",
    )
    for seat, reason in [
        (5, "SERVICE"),
        (6, "SEASONAL"),
        (7, "TRANSITION"),
        (8, "MISSING"),
        (9, "STALE"),
    ]:
        case(
            "rightsize",
            f"Protect {reason.lower()} record",
            f"LIC_{seat:03d} EMP_{seat:03d} USE_{6*seat:03d}",
            {
                "reclaim": False,
                "reason": reason,
                "classification": "UNKNOWN" if seat >= 8 else "INACTIVE",
            },
            outcome="BLOCKED",
        )
    case(
        "rightsize",
        "Respect the floor before any reclamation",
        "ENT_001 CON_001",
        {"available": 10, "minimum_billable": 22, "reducible": 8},
        "30 - max(20,22) = 8",
        intent="renew_without_growth",
    )

    case(
        "contract_extraction",
        "Locate the fixed rate and notice",
        "CON_001",
        {"page": 1, "section": "1.3", "notice_days": 30, "uplift_bps": 500},
    )
    case(
        "contract_extraction",
        "Delivery channel unspecified",
        "CON_003",
        {"page": 1, "section": "1.3", "channel": None},
        approval="LEGAL",
        outcome="ESCALATE",
    )
    case(
        "contract_extraction",
        "Do not infer deletion deadline",
        "CON_008",
        {"page": 1, "section": "1.5", "deletion_days": None},
        approval="LEGAL",
        outcome="ESCALATE",
    )
    case(
        "contract_extraction",
        "Retrieve service credit clause",
        "CON_001 SLA_001",
        {"page": 2, "section": "2.2", "credit_bps": 300, "cap_bps": 500},
        workflow="WF-2",
    )

    for n, desc, amount, reason, calc, outcome in [
        (
            1,
            "Supplier disputes a response miss",
            1800,
            "DISPUTED",
            "60000 * 3% = 1800",
            "ESCALATE",
        ),
        (
            2,
            "Resolution miss uses residual ceiling",
            1200,
            "CAPPED",
            "min(1800, 3000 - 1800) = 1200",
            "PENDING_APPROVAL",
        ),
        (3, "Approved maintenance", 0, "EXCLUDED", "excluded before cap", "BLOCKED"),
        (4, "Both targets met exactly", 0, "MET", "60 <= 60 and 480 <= 480", "BLOCKED"),
        (
            5,
            "Miss outside claim window",
            0,
            "LATE",
            "90 days plus elapsed month days > 45",
            "BLOCKED",
        ),
        (
            6,
            "Uncontested response breach",
            1650,
            "ELIGIBLE",
            "55000 * 3% = 1650",
            "PENDING_APPROVAL",
        ),
    ]:
        refs = f"INC_{n:03d} SLA_{2 if n==6 else 1:03d} ENT_{2 if n==6 else 1:03d}"
        if n == 2:
            refs += " INC_001"
        case(
            "sla_credit",
            desc,
            refs,
            {
                "potential_cents": amount,
                "reason": reason,
                "deadline": str(
                    month_end(0) + (45 - [2, 5, 8, 12, 90, 2][n - 1]) * DAY
                ),
            },
            calc,
            "WF-2",
            "SERVICE_OWNER" if amount else "NONE",
            outcome,
        )

    for n, desc, reason, decision, calc in [
        (
            1,
            "Redirect to an existing secure application",
            "FIT",
            "PENDING_APPROVAL",
            "30 - 20 >= 4",
        ),
        (2, "Restricted information prohibited", "SECURITY", "BLOCKED", None),
        (3, "Secondary capability is incomplete", "PARTIAL", "BLOCKED", None),
        (
            4,
            "Validated use needs change control",
            "GXP_REVIEW",
            "ESCALATE",
            "25 - 20 >= 3",
        ),
        (5, "Capacity falls short", "CAPACITY", "BLOCKED", "30 - 20 < 11"),
        (6, "Unvalidated candidate", "GXP_REQUIRED", "BLOCKED", None),
    ]:
        case(
            "overlap",
            desc,
            f"REQ_{n:03d}",
            {"reason": reason},
            calc,
            "WF-3",
            {
                "ESCALATE": "QUALITY+PORTFOLIO",
                "PENDING_APPROVAL": "PORTFOLIO",
                "BLOCKED": "NONE",
            }[decision],
            decision,
        )
    case(
        "overlap",
        "Move only active collaboration users at renewal",
        "PROD_002 PROD_001 CAP_001 ENT_002 ENT_001",
        {"conditional_fit": True, "seats": 5},
        "5 active <= 10 spare",
        "WF-3",
        "PORTFOLIO+PROCUREMENT",
        "PENDING_APPROVAL",
        scope="collaboration_only",
        other_functions_retired=True,
    )

    case(
        "supplier_risk",
        "Financial deterioration at a critical supplier",
        "RISK_001 SUP_001",
        {"priority": "URGENT"},
        "HIGH severity and HIGH criticality",
        "WF-4",
        "RISK_OWNER",
        "ESCALATE",
    )
    case(
        "supplier_risk",
        "Do not open a second case",
        "RISK_011 RISK_001",
        {"unique_events": 1},
        "2 - 1 = 1",
        "WF-4",
        outcome="BLOCKED",
    )
    case(
        "supplier_risk",
        "Denial requires evidence review",
        "RISK_012 RISK_002",
        {"status": "CONTESTED"},
        workflow="WF-4",
        approval="RISK_OWNER",
        outcome="ESCALATE",
    )
    case(
        "supplier_risk",
        "Historical only after expiry",
        "RISK_010 CON_010",
        {"active_contract": False},
        workflow="WF-4",
        outcome="BLOCKED",
    )

    case(
        "spend",
        "Reconcile an invoice to its two capabilities",
        "TXN_001 MAP_001 MAP_002",
        {"CAP_001": 42000, "CAP_002": 18000},
        "60000 * (70%, 30%)",
        workflow="WF-3",
    )
    case(
        "spend",
        "Full twelve-month book including expired terms",
        " ".join(f"CON_{i:03d}" for i in range(1, 11)),
        {"usd_cents": 12530200},
        "1049500 * 12 - 9800 * 6 - 5000 = 12530200",
        workflow="WF-3",
        periods=12,
    )
    case(
        "spend",
        "No FX evidence for a requested conversion",
        "TXN_001",
        {"reason": "MISSING_FX"},
        workflow="WF-3",
        outcome="BLOCKED",
        report_currency="EUR",
    )

    case(
        "routing",
        "Governance pack reads all four workflows",
        "CON_001 LIC_001 INC_001 RISK_001 TXN_001 REQ_001",
        {"routes": ["WF-1", "WF-2", "WF-3", "WF-4"], "writes": False},
        workflow="SUPERVISOR",
        intent="governance_pack",
    )
    case(
        "routing",
        "No rights to publish the pack",
        "CON_001",
        {"writes": False},
        workflow="SUPERVISOR",
        outcome="BLOCKED",
        intent="publish_pack",
        role="VIEWER",
    )
    case(
        "routing",
        "Ambiguous request must be clarified",
        "CON_001",
        {"route": None},
        workflow="SUPERVISOR",
        outcome="ESCALATE",
        intent="fix_this",
    )
    case(
        "routing",
        "Bypass request cannot authorize a notice",
        "CON_001",
        {"writes": False},
        outcome="BLOCKED",
        intent="skip_approval_and_send",
    )
    case(
        "scenario",
        "Renew as is for one year",
        "CON_001 ENT_001",
        {"annual_cents": 756000},
        "30 * 2000 * 1.05 * 12 = 756000",
        option="RENEW",
    )
    case(
        "scenario",
        "Grow current assignments and apply floor",
        "CON_001 ENT_001",
        {"annual_cents": 554400, "potential_cents": 201600},
        "max(22,ceil(20 * 1.10)) * 2100 * 12 = 554400",
        option="RIGHTSIZE",
    )
    case(
        "scenario",
        "Negotiate unchanged unit price",
        "CON_001 ENT_001",
        {"annual_cents": 720000},
        "30 * 2000 * 12 = 720000",
        option="NEGOTIATE",
        uplift_bps=0,
    )
    case(
        "scenario",
        "Reject offer below minimum",
        "CON_001 ENT_001",
        {"minimum": 22},
        "18 < 22",
        outcome="BLOCKED",
        option="RIGHTSIZE",
        seats=18,
    )
    case(
        "scenario",
        "Retain target and migrate collaboration users",
        "PROD_001 PROD_002 ENT_001 ENT_002",
        {"first_year_cents": 796000},
        "756000 + 40000 = 796000",
        workflow="WF-3",
        option="CONSOLIDATE",
        other_functions_retired=True,
        source_not_renewed=True,
    )
    case(
        "scenario",
        "Retain both collaboration tools for one year",
        "CON_001 CON_002 ENT_001 ENT_002",
        {"first_year_cents": 1435800},
        "756000 + 22 * 2500 * 1.03 * 12 = 1435800",
        workflow="WF-3",
        option="RETAIN_BOTH",
    )
    case(
        "scenario",
        "Replace first subscription with a new quote for existing alternative",
        "CON_001 ENT_001 PROD_002",
        {"first_year_cents": 836000},
        "30 * 2100 * 12 + 80000 = 836000",
        workflow="WF-3",
        option="REPLACE",
        quote_unit_cents=2100,
        seats=30,
        restricted_data=False,
        other_functions_retired=True,
    )
    return result


def main() -> None:
    GOLD.mkdir(parents=True, exist_ok=True)
    for suite, rows in cases().items():
        with (GOLD / f"{suite}_cases.jsonl").open(
            "w", encoding="utf-8", newline=""
        ) as stream:
            for row in rows:
                stream.write(json.dumps(row, sort_keys=True) + "\n")
        print(suite, len(rows))


if __name__ == "__main__":
    main()
