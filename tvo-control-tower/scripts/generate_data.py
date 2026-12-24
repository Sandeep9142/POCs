"""Build the interconnected synthetic source tables from a fixed business calendar."""

import csv
import os
from datetime import date, timedelta
from pathlib import Path
from random import Random
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CSV = DATA / "synthetic"
PDF = DATA / "contracts"
GOLD = DATA / "golden"
AS_OF = date.fromisoformat(os.getenv("TVO_REFERENCE_DATE", "2026-12-24"))
SEED = int(os.getenv("TVO_SEED", "4217"))
DAY = timedelta(days=1)
Row = dict[str, Any]
Tables = dict[str, list[Row]]

# Table, identifier prefix, cardinality, ordered field definitions.
# References point to the first field (primary key) of another table.
SCHEMA = {
    "business_units": ("BU", 3, "business_unit_id:id name:text"),
    "contract_terms": (
        "TERM",
        40,
        "term_id:id contract_id:@contracts section:text category:PRICE|RENEWAL|RESTRICTION|SLA clause:text review_required:bool",
    ),
    "renewals": (
        "REN",
        10,
        "renewal_id:id contract_id:@contracts expiry_date:date notice_due:date status:EXPIRED|MISSED|DUE_TODAY|UPCOMING proposed_annual_cents:pos",
    ),
    "opportunities": (
        "OPP",
        15,
        "opportunity_id:id contract_id:@contracts transaction_id:@expenditure owner_id:@employees title:text category:REBATE|MAINTENANCE|RIGHTSIZE|NEGOTIATE|REUSE opened_date:date stage:IDENTIFIED|FORECAST|COMMITTED|REALIZED|CERTIFIED baseline_cents:pos target_cents:uint potential_cents:pos horizon:MONTH|YEAR currency:USD",
    ),
    "approvals": (
        "APR",
        10,
        "approval_id:id opportunity_id:@opportunities approver_id:@employees role:text requested_date:date decision_date:date? status:PENDING|APPROVED|REJECTED|REVISION_REQUESTED|ESCALATED comment:text",
    ),
    "quality_cases": (
        "QC",
        10,
        "case_id:id contract_id:@contracts license_id:@assignments? usage_id:@usage_history? term_id:@contract_terms? category:USAGE|CONTRACT|PROTECTION|COMPLIANCE|IDENTITY|VERIFICATION opened_date:date status:OPEN|IN_REVIEW|HOLD owner_id:@employees finding:text",
    ),
    "value_records": (
        "VAL",
        10,
        "value_id:id opportunity_id:@opportunities transaction_id:@expenditure approval_id:@approvals? stage:IDENTIFIED|FORECAST|COMMITTED|REALIZED|CERTIFIED kind:SAVINGS|COST_AVOIDANCE amount_cents:pos realized_cents:uint currency:USD recorded_date:date evidence_ref:text certifier_id:@employees? certified_date:date?",
    ),
    "vendors": ("SUP", 5, "supplier_id:id name:text criticality:HIGH|MEDIUM|LOW"),
    "products": (
        "PROD",
        8,
        "product_id:id supplier_id:@vendors name:text gxp:bool restricted_ok:bool migration_cents:uint",
    ),
    "contracts": (
        "CON",
        10,
        "contract_id:id product_id:@products start_date:date end_date:date status:ACTIVE|EXPIRED notice_days:pos auto_renew:bool uplift_bps:uint growth_bps:uint review_clause:NONE|NOTICE_CHANNEL|DELETION_WINDOW currency:USD pdf_file:text supplier_id:@vendors description:text billing_cycle:MONTHLY|ANNUAL annual_fee_cents:pos",
    ),
    "employees": (
        "EMP",
        100,
        "employee_id:id department_id:@departments alias:text profile:STANDARD|SERVICE|SEASONAL|TRANSITION departure_date:date? full_name:text job_title:text business_unit_id:@business_units manager_id:@employees?",
    ),
    "departments": (
        "DEPT",
        5,
        "department_id:id name:text cost_center:text business_unit_id:@business_units",
    ),
    "capabilities": ("CAP", 6, "capability_id:id name:text"),
    "application_capabilities": (
        "MAP",
        16,
        "mapping_id:id product_id:@products capability_id:@capabilities fit:FULL|PARTIAL weight_bps:pos",
    ),
    "entitlements": (
        "ENT",
        10,
        "entitlement_id:id contract_id:@contracts purchased:pos minimum:pos seat_month_cents:pos product_id:@products reassignment:STANDARD|LOCKED",
    ),
    "assignments": (
        "LIC",
        200,
        "license_id:id entitlement_id:@entitlements employee_id:@employees assigned_date:date released_date:date?",
    ),
    "usage_history": (
        "USE",
        1200,
        "usage_id:id license_id:@assignments snapshot_date:date observed_date:date? sessions_90d:uint? classification:ACTIVE|INACTIVE|UNKNOWN last_used_date:date?",
    ),
    "expenditure": (
        "TXN",
        120,
        "transaction_id:id contract_id:@contracts department_id:@departments period:month amount_cents:pos currency:USD invoice_ref:text license_cents:pos maintenance_cents:uint rebate_cents:uint credit_memo:text?",
    ),
    "sla_terms": (
        "SLA",
        10,
        "sla_id:id contract_id:@contracts p1_response_min:pos p1_resolution_min:pos p2_response_min:pos p2_resolution_min:pos credit_bps:pos cap_bps:pos claim_days:pos",
    ),
    "incidents": (
        "INC",
        50,
        "incident_id:id contract_id:@contracts sla_id:@sla_terms priority:P1|P2 resolved_date:date response_min:pos resolution_min:pos exclusion:NONE|APPROVED_MAINTENANCE supplier_met:bool",
    ),
    "risk_events": (
        "RISK",
        12,
        "risk_id:id supplier_id:@vendors contract_id:@contracts event_date:date category:FINANCIAL|CYBER|EOL|COMPLIANCE|DISRUPTION severity:HIGH|MEDIUM|LOW source:FEED|ADVISORY|SUPPLIER assertion:RAISED|DENIED related_id:@risk_events? relation:ORIGINAL|DUPLICATE|CONTRADICTION",
    ),
    "technology_requests": (
        "REQ",
        10,
        "request_id:id employee_id:@employees capability_id:@capabilities candidate_id:@products seats:pos gxp_required:bool restricted:bool requested_date:date",
    ),
}

UNIQUE = {
    "business_units": ["name"],
    "contract_terms": ["contract_id category"],
    "renewals": ["contract_id"],
    "value_records": ["opportunity_id"],
    "approvals": ["opportunity_id requested_date"],
    "departments": ["cost_center"],
    "employees": ["alias"],
    "contracts": ["pdf_file"],
    "application_capabilities": ["product_id capability_id"],
    "entitlements": ["contract_id"],
    "sla_terms": ["contract_id"],
    "assignments": ["entitlement_id employee_id"],
    "usage_history": ["license_id snapshot_date"],
    "expenditure": ["contract_id period"],
}


def fields(table: str) -> dict[str, str]:
    return dict(pair.split(":") for pair in SCHEMA[table][2].split())


def ident(table: str, n: int) -> str:
    return f"{SCHEMA[table][0]}_{n:03d}"


def month_end(back: int) -> date:
    """Zero is the last completed month, even on the first of a month."""
    year, month = divmod(AS_OF.year * 12 + AS_OF.month - 1 - back, 12)
    return date(year, month + 1, 1) - DAY


def read_rows(table: str) -> list[dict[str, str]]:
    with (CSV / f"{table}.csv").open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def index(table: str) -> dict[str, dict[str, str]]:
    key = next(iter(fields(table)))
    return {r[key]: r for r in read_rows(table)}


def build() -> Tables:
    rng = Random(SEED)
    tables: Tables = {name: [] for name in SCHEMA}

    def add(table: str, *values: Any) -> str:
        key = ident(table, len(tables[table]) + 1)
        tables[table].append(dict(zip(fields(table), (key, *values), strict=True)))
        return key

    vendors = [
        add("vendors", name, tier)
        for name, tier in [
            ("Microsoft", "HIGH"),
            ("Atlassian", "MEDIUM"),
            ("Adobe", "HIGH"),
            ("Salesforce", "MEDIUM"),
            ("ServiceNow", "HIGH"),
        ]
    ]
    units = [
        add("business_units", unit)
        for unit in ("Medical Technology", "Global Operations", "Digital Technology")
    ]
    dept_units = [units[i] for i in (0, 0, 1, 1, 2)]
    departments = [
        add("departments", name, f"CC-{i}10", dept_units[i - 1])
        for i, name in enumerate(
            [
                "Research and Development",
                "Quality Assurance",
                "Human Resources",
                "Finance",
                "Information Technology",
            ],
            1,
        )
    ]
    caps = [
        add("capabilities", name)
        for name in [
            "Team collaboration",
            "Controlled documents",
            "Analytics",
            "Service management",
            "Workflow automation",
            "Secure exchange",
        ]
    ]
    products = []
    owners = []
    for i, (name, owner, gxp, secure, primary, secondary) in enumerate(
        [
            ("Microsoft 365 E3", 1, 0, 1, 1, 2),
            ("Confluence", 2, 0, 0, 1, 5),
            ("Adobe Acrobat Pro", 3, 1, 1, 2, 6),
            ("Microsoft Power BI Pro", 1, 0, 0, 3, 1),
            ("ServiceNow ITSM", 5, 0, 1, 4, 5),
            ("Jira Software", 2, 0, 1, 5, 4),
            ("Salesforce Sales Cloud", 4, 0, 1, 3, 6),
            ("Adobe Acrobat Sign", 3, 1, 1, 6, 2),
        ],
        1,
    ):
        owner_id = vendors[owner - 1]
        owners.append(owner_id)
        product = add("products", owner_id, name, gxp, secure, i * 40000)
        products.append(product)
        weight = [7000, 8000, 6500, 9000, 7500, 8500, 6000, 8000][i - 1]
        add("application_capabilities", product, caps[primary - 1], "FULL", weight)
        add(
            "application_capabilities",
            product,
            caps[secondary - 1],
            "PARTIAL",
            10000 - weight,
        )

    employees = []
    first = "Rahul Priya Amit Neha Arjun Ananya Karan Kavya Rohan Meera Dev Nisha Vikram Isha Siddharth Aditi Nikhil Divya Kabir Sneha".split()
    last = "Sharma Singh Verma Gupta Patel Joshi Mehta Das Nair Rao Kapoor Sen Roy Kumar Shah Bhat Choudhury Menon Reddy Jain".split()
    titles = [
        ("Research Engineer", "Clinical Systems Analyst", "Technical Program Manager"),
        ("Validation Engineer", "Quality Specialist", "Regulatory Affairs Analyst"),
        ("People Partner", "Talent Acquisition Specialist", "HR Operations Analyst"),
        ("Financial Analyst", "Sourcing Specialist", "Management Accountant"),
        ("Application Engineer", "IT Asset Analyst", "Service Delivery Manager"),
    ]
    leads = [
        "Director of Research",
        "Head of Quality",
        "HR Director",
        "Finance Controller",
        "Chief Information Officer",
    ]
    for i in range(1, 101):
        profile = {5: "SERVICE", 6: "SEASONAL", 7: "TRANSITION"}.get(i, "STANDARD")
        dept = (i - 1) % 5
        full_name = f"{first[(i-1)%20]} {last[((i-1)%20+3*((i-1)//20))%20]}"
        title = titles[dept][((i - 1) // 5) % 3] if i < 96 else leads[dept]
        if i == 94:
            title = "Financial Assurance Manager"
        if profile == "SERVICE":
            full_name, title = "Collaboration Archive", "Service Account"
        manager = (
            ident("employees", 96 + dept)
            if i < 96
            else (None if i == 100 else "EMP_100")
        )
        employees.append(
            add(
                "employees",
                departments[dept],
                f"usr{i:04d}" if i != 5 else "svc_archive",
                profile,
                AS_OF - 10 * DAY if i == 4 else None,
                full_name,
                title,
                dept_units[dept],
                manager,
            )
        )

    contracts = []
    product_numbers = [1, 2, 3, 4, 5, 6, 7, 8, 5, 6]
    for i, number in enumerate(product_numbers, 1):
        start = month_end(15 + (i - 1) % 6) + DAY
        end = (
            month_end(0)
            if i == 10
            else AS_OF + [35, 60, 15, 180, 90, 120, 270, 45, 365][i - 1] * DAY
        )
        purchased = [30, 22, 25, 28, 24, 30, 21, 26, 20, 25][i - 1]
        price = 1500 + i * 500
        contract = add(
            "contracts",
            products[number - 1],
            start,
            end,
            "EXPIRED" if i == 10 else "ACTIVE",
            [30, 60, 45, 90, 60, 30, 90, 30, 60, 45][i - 1],
            int(i % 3 != 0 and i != 10),
            [500, 300, 0, 400, 250, 350, 600, 200, 300, 0][i - 1],
            [1000, 500, 0][(i - 1) % 3],
            {3: "NOTICE_CHANNEL", 8: "DELETION_WINDOW"}.get(i, "NONE"),
            "USD",
            f"CON_{i:03d}.pdf",
            owners[number - 1],
            f"{tables['products'][number-1]['name']} - {tables['departments'][(i-1)%5]['name']} subscription",
            "ANNUAL" if i in (3, 8) else "MONTHLY",
            purchased * price * 12,
        )
        contracts.append(contract)
        entitlement = add(
            "entitlements",
            contract,
            purchased,
            22 if i == 1 else purchased - 5,
            price,
            products[number - 1],
            "LOCKED" if i in (3, 8) else "STANDARD",
        )
        for seat in range(1, 21):
            # Two disjoint cohorts for each repeated product.
            person = ((i - 1) * 20 + seat - 1) % 100
            license_id = add(
                "assignments",
                entitlement,
                employees[person],
                start + DAY * rng.randrange(25),
                end if i == 10 else None,
            )
            monthly = [rng.randint(3, 20) + offset for offset in range(8)]
            for back in reversed(range(6)):
                snapshot = month_end(back)
                observed = snapshot
                sessions = sum(monthly[5 - back : 8 - back])
                if (
                    (seat == 2 and i != 9)
                    or (i == 1 and seat == 9)
                    or (i in (1, 6) and 4 <= seat <= 7)
                    or (i == 2 and seat > 6)
                ):
                    sessions = 0
                if i == 1 and seat == 9 and back == 1:
                    observed = month_end(0) - 45 * DAY
                    sessions = 0
                if i == 1 and back == 0:
                    if seat == 8:
                        observed = sessions = None
                    elif seat == 9:
                        observed = snapshot - 45 * DAY
                        sessions = 0
                last_used = None
                if observed:
                    last_used = (
                        observed - DAY * (seat % 6)
                        if sessions
                        else month_end(5) - 120 * DAY
                    )
                    if i == 1 and seat in (10, 11, 12):
                        stop = month_end(0) - DAY * ((seat - 9) * 30)
                        last_used = min(observed, stop)
                        idle = (observed - last_used).days
                        sessions = max(0, 90 - idle) // 3 if idle < 90 else 0
                        if idle < 90:
                            sessions = max(1, sessions)
                usage = (
                    "UNKNOWN"
                    if observed is None or (snapshot - observed).days > 30
                    else ("ACTIVE" if sessions else "INACTIVE")
                )
                add(
                    "usage_history",
                    license_id,
                    snapshot,
                    observed,
                    sessions,
                    usage,
                    last_used,
                )
        for back in reversed(range(12)):
            period = month_end(back).isoformat()[:7]
            fee = purchased * price
            if i == 4 and back >= 6:
                fee = fee * 9 // 10
            maintenance = fee // 10 if i in (5, 9) else 0
            rebate = {4: 2000, 7: 3000}.get(i, 0) if back == 0 else 0
            invoice = f"INV-{i:02d}-" + ("ANNUAL" if i in (3, 8) else period)
            add(
                "expenditure",
                contract,
                departments[(i - 1) % 5],
                period,
                fee - rebate,
                "USD",
                invoice,
                fee - maintenance,
                maintenance,
                rebate,
                f"CM-{i:02d}-{period}" if rebate else None,
            )
        premium = i in (3, 5, 8)
        targets = (
            (10, 90, 45, 360, 400, 800, 30)
            if premium
            else (15, 120, 60, 480, 300, 500, 45)
        )
        sla = add("sla_terms", contract, *targets)
        c = tables["contracts"][-1]
        due = end - c["notice_days"] * DAY
        status = (
            "EXPIRED"
            if end < AS_OF
            else (
                "MISSED" if due < AS_OF else "DUE_TODAY" if due == AS_OF else "UPCOMING"
            )
        )
        add(
            "renewals",
            contract,
            end,
            due,
            status,
            (c["annual_fee_cents"] * (10000 + c["uplift_bps"]) + 5000) // 10000,
        )
        renew = (
            "Automatic extension unless cancelled"
            if c["auto_renew"]
            else "Signed extension required"
        )
        restrict = (
            "Named seats remain locked for the term"
            if i in (3, 8)
            else "Remove the previous grant before reassignment"
        )
        pricing = f"USD {purchased*price*12//100:,} annual rate for {purchased} seats from {start} through {end}."
        if i == 4:
            pricing += f" A 10% introductory discount applied through {month_end(6)}."
        if i in (5, 9):
            pricing += " Includes 10% maintenance."
        for section, category, clause in [
            ("1.2", "PRICE", pricing),
            (
                "1.3",
                "RENEWAL",
                f"{renew}. Give {c['notice_days']} days notice. Renewal uplift {c['uplift_bps']/100:.2f}%.",
            ),
            (
                "1.2-1.5",
                "RESTRICTION",
                f"Minimum {tables['entitlements'][-1]['minimum']} seats at renewal. {restrict}. Termination for breach after a 30-day cure period.",
            ),
            (
                "2.1-2.4",
                "SLA",
                f"P1 response/resolution {targets[0]}/{targets[1]} minutes. P2 {targets[2]}/{targets[3]} minutes. Either miss earns {targets[4]//100}% capped at {targets[5]//100}% monthly. Exclude approved maintenance. File within {targets[6]} days.",
            ),
        ]:
            review = (category == "RENEWAL" and i == 3) or (
                category == "RESTRICTION" and i == 8
            )
            if review:
                clause += (
                    " Notice channel unspecified."
                    if i == 3
                    else " Deletion window unspecified."
                )
            add("contract_terms", contract, section, category, clause, int(review))
        for pos, (priority, response, resolution, age) in enumerate(
            [
                ("P1", 25, 110, 2),
                ("P2", 45, 510, 5),
                ("P1", 40, 200, 8),
                ("P2", 60, 480, 12),
                ("P1", 16, 150, 90),
            ]
        ):
            excluded = pos == 2 and i % 2 == 1
            if i > 2:
                age += rng.randrange(0, 5) if pos < 2 else rng.randrange(1, 75)
                response = rng.randrange(4, 30 if priority == "P1" else 80)
                resolution = rng.randrange(
                    max(45, response + 1), 180 if priority == "P1" else 600
                )
            limit = 0 if priority == "P1" else 2
            met = response <= targets[limit] and resolution <= targets[limit + 1]
            reported = met or excluded or (pos == 0 and i % 2 == 1)
            add(
                "incidents",
                contract,
                sla,
                priority,
                month_end(0) - age * DAY,
                response,
                resolution,
                "APPROVED_MAINTENANCE" if excluded else "NONE",
                int(reported),
            )
    for i, contract in enumerate(contracts):
        supplier = owners[product_numbers[i] - 1]
        add(
            "risk_events",
            supplier,
            contract,
            month_end(0) - (14 - i) * DAY,
            ["FINANCIAL", "CYBER", "EOL", "COMPLIANCE", "DISRUPTION"][i % 5],
            ["HIGH", "MEDIUM", "LOW"][i % 3],
            "FEED",
            "RAISED",
            None,
            "ORIGINAL",
        )
    for n, source, assertion, relation in [
        (0, "ADVISORY", "RAISED", "DUPLICATE"),
        (1, "SUPPLIER", "DENIED", "CONTRADICTION"),
    ]:
        r = tables["risk_events"][n]
        add(
            "risk_events",
            r["supplier_id"],
            r["contract_id"],
            month_end(0) - DAY,
            r["category"],
            r["severity"],
            source,
            assertion,
            r["risk_id"],
            relation,
        )
    for i, (cap, product, seats, gxp, restricted) in enumerate(
        [
            (1, 1, 4, 0, 1),
            (1, 2, 1, 0, 1),
            (2, 1, 1, 0, 0),
            (2, 3, 3, 1, 1),
            (1, 1, 11, 0, 0),
            (3, 7, 1, 1, 0),
            (3, 4, 2, 0, 0),
            (4, 5, 2, 0, 1),
            (5, 6, 3, 0, 0),
            (6, 8, 1, 1, 1),
        ],
        1,
    ):
        add(
            "technology_requests",
            employees[30 + i],
            caps[cap - 1],
            products[product - 1],
            seats,
            gxp,
            restricted,
            AS_OF - i * DAY,
        )
    # Historical decision examples. State and evidence are supplied facts.
    plans = [
        (4, "REBATE", "Recover analytics billing discrepancy", "CERTIFIED", 2000),
        (7, "REBATE", "Recover duplicate sales add-on charge", "REALIZED", 3000),
        (5, "MAINTENANCE", "Reduce next service support charge", "COMMITTED", 4800),
        (9, "MAINTENANCE", "Apply support tier concession", "COMMITTED", 6000),
        (6, "RIGHTSIZE", "Review five surplus project seats", "FORECAST", 270000),
        (
            1,
            "RIGHTSIZE",
            "Reduce eight unassigned productivity seats",
            "FORECAST",
            192000,
        ),
        (2, "REUSE", "Reuse collaboration capacity across teams", "IDENTIFIED", 60000),
        (3, "NEGOTIATE", "Review validated document pricing", "IDENTIFIED", 45000),
        (8, "NEGOTIATE", "Clarify regulated signature addendum", "IDENTIFIED", 85800),
        (7, "RIGHTSIZE", "Return one spare sales seat at renewal", "FORECAST", 60000),
        (4, "RIGHTSIZE", "Reduce analytics pool by five seats", "IDENTIFIED", 210000),
        (2, "RIGHTSIZE", "Retire two spare collaboration seats", "IDENTIFIED", 60000),
        (
            1,
            "NEGOTIATE",
            "Negotiate a volume discount instead of reducing seats",
            "IDENTIFIED",
            36000,
        ),
        (5, "REUSE", "Allocate two unused service desk seats", "IDENTIFIED", 96000),
        (
            6,
            "NEGOTIATE",
            "Request a 3.5% discount on project tooling",
            "IDENTIFIED",
            56700,
        ),
    ]
    reviews = [
        (
            99,
            "Finance Controller",
            "APPROVED",
            "Reconcile the analytics rebate against the final invoice.",
        ),
        (
            99,
            "Finance Controller",
            "APPROVED",
            "Duplicate add-on confirmed by the billing owner.",
        ),
        (
            100,
            "Chief Information Officer",
            "APPROVED",
            "Apply signed support amendment in the next cycle.",
        ),
        (
            99,
            "Finance Controller",
            "APPROVED",
            "Support concession signed for one billing period.",
        ),
        (
            100,
            "Chief Information Officer",
            "APPROVED",
            "Approve the forecast for sourcing review only.",
        ),
        (
            100,
            "Chief Information Officer",
            "PENDING",
            "Awaiting owner confirmation of the renewal floor.",
        ),
        (
            96,
            "Director of Research",
            "REJECTED",
            "The proposed space does not support controlled content.",
        ),
        (
            97,
            "Head of Quality",
            "REVISION_REQUESTED",
            "Provide the validated configuration and channel evidence.",
        ),
        (97, "Head of Quality", "ESCALATED", "Refer the retention ambiguity to Legal."),
        (
            99,
            "Finance Controller",
            "PENDING",
            "Check the pipeline for new sales hires.",
        ),
    ]
    close = month_end(0)
    for i, (number, kind, title, stage, benefit) in enumerate(plans, 1):
        c = tables["contracts"][number - 1]
        txn = tables["expenditure"][number * 12 - 1]
        monthly = kind in ("REBATE", "MAINTENANCE")
        baseline = c["annual_fee_cents"] // (12 if monthly else 1)
        opened = close - (42 - i) * DAY if i <= 4 else AS_OF - (25 - i) * DAY
        owner = employees[79 + number % 5]
        opp = add(
            "opportunities",
            c["contract_id"],
            txn["transaction_id"],
            owner,
            title,
            kind,
            opened,
            stage,
            baseline,
            baseline - benefit,
            benefit,
            "MONTH" if monthly else "YEAR",
            "USD",
        )
        approval = None
        if i <= len(reviews):
            reviewer, role, status, comment = reviews[i - 1]
            approval = add(
                "approvals",
                opp,
                employees[reviewer - 1],
                role,
                opened + DAY,
                None if status == "PENDING" else opened + 4 * DAY,
                status,
                comment,
            )
        if i in (7, 8, 9, 14, 15):
            continue
        paid = stage in ("REALIZED", "CERTIFIED")
        evidence = (
            txn["credit_memo"]
            if paid
            else f"AMD-{number:03d}" if stage == "COMMITTED" else txn["invoice_ref"]
        )
        add(
            "value_records",
            opp,
            txn["transaction_id"],
            approval,
            stage,
            "COST_AVOIDANCE" if kind == "NEGOTIATE" else "SAVINGS",
            benefit,
            benefit if paid else 0,
            "USD",
            close if i <= 4 else AS_OF,
            evidence,
            "EMP_094" if stage == "CERTIFIED" else None,
            AS_OF if stage == "CERTIFIED" else None,
        )

    for number, seat, reading, term, kind, status, owner, note in [
        (1, 8, 48, None, "USAGE", "OPEN", 100, "No telemetry at month end."),
        (
            1,
            9,
            54,
            None,
            "USAGE",
            "IN_REVIEW",
            100,
            "Telemetry is more than 30 days old.",
        ),
        (
            3,
            None,
            None,
            10,
            "CONTRACT",
            "OPEN",
            97,
            "Confirm notice channel before extension.",
        ),
        (
            8,
            None,
            None,
            31,
            "CONTRACT",
            "IN_REVIEW",
            97,
            "Agree deletion period for signing records.",
        ),
        (
            3,
            42,
            None,
            11,
            "PROTECTION",
            "HOLD",
            97,
            "Validated seat is locked until expiry.",
        ),
        (
            8,
            None,
            None,
            31,
            "COMPLIANCE",
            "HOLD",
            97,
            "Require Quality approval for signature workflow migration.",
        ),
        (
            1,
            None,
            None,
            4,
            "VERIFICATION",
            "IN_REVIEW",
            100,
            "Review disputed P1 response time with the service owner.",
        ),
        (
            1,
            5,
            None,
            None,
            "PROTECTION",
            "HOLD",
            100,
            "Preserve the archive service account.",
        ),
        (
            1,
            4,
            None,
            None,
            "IDENTITY",
            "OPEN",
            98,
            "Confirm access closure for departed employee.",
        ),
        (
            1,
            6,
            None,
            None,
            "VERIFICATION",
            "HOLD",
            96,
            "Confirm seasonal return before reassignment.",
        ),
    ]:
        add(
            "quality_cases",
            contracts[number - 1],
            ident("assignments", seat) if seat else None,
            ident("usage_history", reading) if reading else None,
            ident("contract_terms", term) if term else None,
            kind,
            AS_OF,
            status,
            employees[owner - 1],
            note,
        )
    return tables


def main() -> None:
    CSV.mkdir(parents=True, exist_ok=True)
    for table, rows in build().items():
        with (CSV / f"{table}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(fields(table)), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
        print(table, len(rows))


if __name__ == "__main__":
    main()
