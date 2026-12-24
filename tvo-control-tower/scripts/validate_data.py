"""Validate the local fixture release. No databases, network calls or model runs."""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
import argparse
from io import BytesIO
from typing import Any, Callable


from generate_data import (
    AS_OF,
    CSV,
    DATA,
    GOLD,
    PDF,
    SCHEMA,
    SEED,
    UNIQUE,
    build,
    fields,
    month_end,
)
from generate_golden_cases import SUITES, cases

Rows = dict[str, dict[str, dict[str, str]]]
USE_CASES = (
    "Renewal intelligence",
    "License rightsizing",
    "Contract intelligence",
    "SLA credit and obligations",
    "Overlap and consolidation",
    "Supplier risk",
    "Spend to capability",
    "Governance packs",
    "Scenario modelling",
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def parse_value(value: str, spec: str, prefix: str) -> bool:
    if not value.strip():
        return spec.endswith("?") and value == ""
    kind = spec.rstrip("?")
    if kind.startswith("@") or kind == "text":
        return value == value.strip()
    if kind == "id":
        return bool(re.fullmatch(prefix + r"_[0-9]{3,4}", value))
    if kind in ("uint", "pos", "bool"):
        return (
            value.isascii()
            and value.isdecimal()
            and (kind != "pos" or int(value) > 0)
            and (kind != "bool" or value in ("0", "1"))
        )
    if kind in ("date", "month"):
        stamp = value + ("-01" if kind == "month" else "")
        return date.fromisoformat(stamp).isoformat() == stamp
    return value in kind.split("|")


def read_table(table: str) -> dict[str, dict[str, str]]:
    prefix, count, _ = SCHEMA[table]
    schema = fields(table)
    pk = next(iter(schema))
    with (CSV / f"{table}.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == list(schema), "incorrect columns")
        records = list(reader)
    result = {}
    for number, row in enumerate(records, 2):
        require(
            None not in row and None not in row.values(),
            f"wrong field count at line {number}",
        )
        for name, spec in schema.items():
            require(
                parse_value(row[name], spec, prefix), f"invalid {name} at line {number}"
            )
        require(row[pk] not in result, f"duplicate key {row[pk]}")
        result[row[pk]] = row
    for combination in UNIQUE.get(table, []):
        keys = {tuple(r[k] for k in combination.split()) for r in records}
        require(len(keys) == len(records), f"duplicate {combination}")
    require(len(result) == count, f"expected {count}, got {len(result)}")
    return result


def references(t: Rows) -> None:
    for table, rows in t.items():
        for key, row in rows.items():
            for field, spec in fields(table).items():
                if spec.startswith("@") and row[field]:
                    require(
                        row[field] in t[spec[1:].rstrip("?")],
                        f"{key}: orphan {field} {row[field]}",
                    )


def commercial(t: Rows) -> None:
    contracts = t["contracts"]
    for key, c in contracts.items():
        require(
            c["start_date"] < c["end_date"] and c["start_date"] <= str(AS_OF),
            key + " term",
        )
        require(
            (c["status"] == "ACTIVE") == (c["end_date"] >= str(AS_OF)), key + " status"
        )
        require(c["pdf_file"] == key + ".pdf", key + " document name")
    for table in ("entitlements", "sla_terms"):
        require(
            {r["contract_id"] for r in t[table].values()} == set(contracts),
            table + " contract coverage",
        )
    counts = Counter()
    for key, a in t["assignments"].items():
        e = t["entitlements"][a["entitlement_id"]]
        c = contracts[e["contract_id"]]
        emp = t["employees"][a["employee_id"]]
        end = a["released_date"] or str(AS_OF)
        require(
            c["start_date"]
            <= a["assigned_date"]
            <= end
            <= min(str(AS_OF), c["end_date"]),
            key + " assignment interval",
        )
        if emp["departure_date"]:
            require(
                a["assigned_date"] <= emp["departure_date"] <= str(AS_OF),
                key + " departure",
            )
        counts[a["entitlement_id"]] += 1
    for key, e in t["entitlements"].items():
        require(
            0 < int(e["minimum"]) <= int(e["purchased"])
            and counts[key] == 20 <= int(e["purchased"]),
            key + " quantities",
        )
    for key, q in t["technology_requests"].items():
        emp = t["employees"][q["employee_id"]]
        require(
            q["requested_date"] <= str(AS_OF)
            and (
                not emp["departure_date"] or emp["departure_date"] > q["requested_date"]
            ),
            key + " requester or date",
        )


def usage(t: Rows) -> None:
    months = {str(month_end(i)) for i in range(6)}
    prior = {}
    for key, r in sorted(
        t["usage_history"].items(), key=lambda pair: pair[1]["snapshot_date"]
    ):
        a = t["assignments"][r["license_id"]]
        snap = r["snapshot_date"]
        observed = r["observed_date"]
        require(
            snap in months
            and a["assigned_date"] <= snap <= (a["released_date"] or str(AS_OF)),
            key + " coverage",
        )
        require(
            bool(observed) == bool(r["sessions_90d"]), key + " incomplete observation"
        )
        expected = "UNKNOWN"
        if observed:
            require(
                a["assigned_date"] <= observed <= snap, key + " observation interval"
            )
            if (date.fromisoformat(snap) - date.fromisoformat(observed)).days <= 30:
                expected = "ACTIVE" if int(r["sessions_90d"]) else "INACTIVE"
        require(bool(observed) == bool(r["last_used_date"]), key + " missing last use")
        if observed:
            last = r["last_used_date"]
            previous = prior.get(r["license_id"])
            if previous:
                require(
                    previous["last_used_date"] <= last
                    and previous["observed_date"] <= observed,
                    key + " regressed usage date",
                )
                if last == previous["last_used_date"]:
                    require(
                        int(r["sessions_90d"]) <= int(previous["sessions_90d"]),
                        key + " sessions increased without activity",
                    )
            prior[r["license_id"]] = r
            require(
                a["assigned_date"] <= last <= observed,
                key + " last use outside interval",
            )
            require(
                ((date.fromisoformat(observed) - date.fromisoformat(last)).days < 90)
                == (int(r["sessions_90d"]) > 0),
                key + " 90 day activity mismatch",
            )
        require(r["classification"] == expected, key + " incorrect usage class")
    require(
        {r["license_id"] for r in t["usage_history"].values()} == set(t["assignments"]),
        "missing license history",
    )


def spend(t: Rows) -> None:
    amounts = {
        r["contract_id"]: int(r["purchased"]) * int(r["seat_month_cents"])
        for r in t["entitlements"].values()
    }
    weights: dict[str, list[int]] = defaultdict(list)
    for r in t["application_capabilities"].values():
        weights[r["product_id"]].append(int(r["weight_bps"]))
    for key in t["products"]:
        require(sum(weights[key]) == 10000, key + " allocation")
    periods = {str(month_end(i))[:7] for i in range(12)}
    total = allocated = 0
    for key, r in t["expenditure"].items():
        c = t["contracts"][r["contract_id"]]
        fee = int(r["amount_cents"])
        require(
            r["period"] in periods
            and c["start_date"][:7] <= r["period"] <= c["end_date"][:7],
            key + " period",
        )
        gross = amounts[r["contract_id"]]
        if r["contract_id"] == "CON_004" and r["period"] <= str(month_end(6))[:7]:
            gross = gross * 9 // 10
        require(
            int(r["license_cents"]) + int(r["maintenance_cents"]) == gross,
            key + " fee split",
        )
        require(
            bool(r["credit_memo"]) == (int(r["rebate_cents"]) > 0), key + " credit memo"
        )
        require(
            r["currency"] == c["currency"] == "USD"
            and fee == gross - int(r["rebate_cents"]),
            key + " invoice",
        )
        allocated += sum(fee * w // 10000 for w in weights[c["product_id"]])
        total += fee
    require(total == allocated == 12530200, "allocation or annual total mismatch")


def service(t: Rows) -> None:
    used: Counter[tuple[str, str]] = Counter()
    fees = {
        e["contract_id"]: int(e["seat_month_cents"]) * int(e["purchased"])
        for e in t["entitlements"].values()
    }
    amounts = {}
    for key, r in sorted(t["incidents"].items()):
        cid = r["contract_id"]
        c = t["contracts"][cid]
        term = t["sla_terms"][r["sla_id"]]
        d = r["resolved_date"]
        require(
            term["contract_id"] == cid
            and c["start_date"] <= d <= min(str(AS_OF), c["end_date"]),
            key + " SLA linkage",
        )
        require(
            int(r["response_min"]) <= int(r["resolution_min"]), key + " timer order"
        )
        breach = any(
            int(r[col]) > int(term[r["priority"].lower() + "_" + col])
            for col in ("response_min", "resolution_min")
        )
        rates = [int(term[k]) for k in ("credit_bps", "cap_bps")]
        require(rates[0] <= rates[1] <= 10000, key + " credit rates")
        credit, cap = [(fees[cid] * rate + 5000) // 10000 for rate in rates]
        eligible = (
            breach
            and r["exclusion"] == "NONE"
            and (AS_OF - date.fromisoformat(d)).days <= int(term["claim_days"])
        )
        bucket = (cid, d[:7])
        amounts[key] = min(credit, cap - used[bucket]) if eligible else 0
        used[bucket] += amounts[key]
    require(
        [amounts[f"INC_{n:03d}"] for n in range(1, 7)] == [1800, 1200, 0, 0, 0, 1650],
        "claim expectations",
    )


def risks(t: Rows) -> None:
    for key, r in t["risk_events"].items():
        c = t["contracts"][r["contract_id"]]
        require(
            t["products"][c["product_id"]]["supplier_id"] == r["supplier_id"],
            key + " supplier",
        )
        require(
            c["start_date"] <= r["event_date"] <= min(c["end_date"], str(AS_OF)),
            key + " risk date",
        )
        require(
            (r["relation"] == "ORIGINAL") == (not r["related_id"]), key + " relation"
        )
        if r["related_id"]:
            parent = t["risk_events"][r["related_id"]]
            require(
                parent["relation"] == "ORIGINAL"
                and parent["event_date"] <= r["event_date"]
                and all(
                    parent[k] == r[k]
                    for k in ("supplier_id", "contract_id", "category")
                ),
                key + " related event",
            )
            require(
                (r["assertion"] == parent["assertion"])
                == (r["relation"] == "DUPLICATE"),
                key + " assertion",
            )


def organization(t: Rows) -> None:
    people = t["employees"]
    require(
        sum(not r["manager_id"] for r in people.values()) == 1,
        "expected one hierarchy root",
    )
    for key, r in people.items():
        require(
            t["departments"][r["department_id"]]["business_unit_id"]
            == r["business_unit_id"],
            key + " unit differs from department",
        )
        chain = set()
        node = key
        while node:
            require(node not in chain, key + " manager cycle")
            chain.add(node)
            node = people[node]["manager_id"]
            if node:
                require(not people[node]["departure_date"], key + " inactive manager")


def renewals(t: Rows) -> None:
    for key, e in t["entitlements"].items():
        c = t["contracts"][e["contract_id"]]
        p = t["products"][c["product_id"]]
        require(
            e["product_id"] == c["product_id"] and p["supplier_id"] == c["supplier_id"],
            key + " vendor or product",
        )
        require(
            int(c["annual_fee_cents"])
            == 12 * int(e["purchased"]) * int(e["seat_month_cents"]),
            key + " annual price",
        )
    for key, r in t["renewals"].items():
        c = t["contracts"][r["contract_id"]]
        expiry = date.fromisoformat(c["end_date"])
        due = expiry - timedelta(days=int(c["notice_days"]))
        require(
            str(due) == r["notice_due"] and c["end_date"] == r["expiry_date"],
            key + " deadline",
        )
        state = (
            "EXPIRED"
            if expiry < AS_OF
            else (
                "MISSED" if due < AS_OF else "DUE_TODAY" if due == AS_OF else "UPCOMING"
            )
        )
        require(r["status"] == state, key + " renewal status")
        expected = (
            int(c["annual_fee_cents"]) * (10000 + int(c["uplift_bps"])) + 5000
        ) // 10000
        require(int(r["proposed_annual_cents"]) == expected, key + " uplift")
        terms = {
            q["category"]: q
            for q in t["contract_terms"].values()
            if q["contract_id"] == r["contract_id"]
        }
        require(
            set(terms) == {"PRICE", "RENEWAL", "RESTRICTION", "SLA"},
            key + " clause categories",
        )
        require(
            c["start_date"] in terms["PRICE"]["clause"]
            and c["end_date"] in terms["PRICE"]["clause"]
            and c["notice_days"] + " days" in terms["RENEWAL"]["clause"],
            key + " dates in terms",
        )
        require(
            sum(int(q["review_required"]) for q in terms.values())
            == int(c["review_clause"] != "NONE"),
            key + " review flag",
        )


def decisions(t: Rows) -> None:
    decisions_by_id = {}
    for key, r in t["approvals"].items():
        opp = t["opportunities"][r["opportunity_id"]]
        require(
            opp["owner_id"] != r["approver_id"]
            and t["employees"][r["approver_id"]]["job_title"] == r["role"],
            key + " approval role",
        )
        require(
            opp["opened_date"] <= r["requested_date"] <= str(AS_OF),
            key + " request date",
        )
        require(
            (r["status"] == "PENDING") == (not r["decision_date"]),
            key + " decision missing or premature",
        )
        if r["decision_date"]:
            require(
                r["requested_date"] <= r["decision_date"] <= str(AS_OF),
                key + " decision timing",
            )
        if r["status"] != "APPROVED":
            require(
                opp["stage"] in ("IDENTIFIED", "FORECAST"), key + " unapproved benefit"
            )
        decisions_by_id[r["opportunity_id"]] = r
    for key, r in t["opportunities"].items():
        c = t["contracts"][r["contract_id"]]
        tx = t["expenditure"][r["transaction_id"]]
        require(
            tx["contract_id"] == c["contract_id"]
            and c["start_date"] <= r["opened_date"] <= min(str(AS_OF), c["end_date"]),
            key + " source or date",
        )
        require(
            int(r["baseline_cents"])
            == int(c["annual_fee_cents"]) // (12 if r["horizon"] == "MONTH" else 1),
            key + " baseline",
        )
        require(
            int(r["baseline_cents"]) - int(r["target_cents"])
            == int(r["potential_cents"]),
            key + " potential",
        )
        if r["stage"] in ("COMMITTED", "REALIZED", "CERTIFIED"):
            require(
                decisions_by_id[key]["status"] == "APPROVED", key + " approval required"
            )
            require(
                any(v["opportunity_id"] == key for v in t["value_records"].values()),
                key + " missing evidence",
            )


def values(t: Rows) -> None:
    credited = set()
    for key, v in t["value_records"].items():
        opp = t["opportunities"][v["opportunity_id"]]
        tx = t["expenditure"][v["transaction_id"]]
        a = t["approvals"].get(v["approval_id"])
        require(
            opp["transaction_id"] == v["transaction_id"]
            and v["stage"] == opp["stage"]
            and opp["currency"] == tx["currency"] == v["currency"],
            key + " inconsistent financial evidence",
        )
        require(
            opp["opened_date"] <= v["recorded_date"] <= str(AS_OF)
            and v["amount_cents"] == opp["potential_cents"],
            key + " record date or value",
        )
        if a:
            require(
                a["opportunity_id"] == opp["opportunity_id"]
                and a["requested_date"] <= v["recorded_date"],
                key + " decision link",
            )
        if v["stage"] in ("COMMITTED", "REALIZED", "CERTIFIED"):
            require(
                a is not None
                and a["status"] == "APPROVED"
                and a["decision_date"] <= v["recorded_date"],
                key + " approval before recognition",
            )
        if v["stage"] in ("REALIZED", "CERTIFIED"):
            require(
                v["evidence_ref"] == tx["credit_memo"]
                and v["realized_cents"] == tx["rebate_cents"] == v["amount_cents"],
                key + " realized without evidence",
            )
            require(
                v["evidence_ref"] not in credited
                and tx["period"] <= v["recorded_date"][:7],
                key + " duplicate or future credit",
            )
            credited.add(v["evidence_ref"])
        else:
            require(v["realized_cents"] == "0", key + " unrealized")
            if v["stage"] == "COMMITTED":
                require(
                    v["evidence_ref"].startswith("AMD-")
                    and int(v["amount_cents"]) * 2 == int(tx["maintenance_cents"]),
                    key + " amendment",
                )
            else:
                require(
                    v["evidence_ref"] == tx["invoice_ref"], key + " baseline invoice"
                )
        if v["stage"] == "CERTIFIED":
            require(
                v["certifier_id"] not in ("", a["approver_id"], opp["owner_id"])
                and v["recorded_date"] <= v["certified_date"] <= str(AS_OF),
                key + " independent certification",
            )
        else:
            require(
                not v["certifier_id"] and not v["certified_date"],
                key + " premature certification",
            )
    require(
        credited
        == {tx["credit_memo"] for tx in t["expenditure"].values() if tx["credit_memo"]},
        "unmatched rebate",
    )


def quality(t: Rows) -> None:
    for key, q in t["quality_cases"].items():
        require(q["opened_date"] <= str(AS_OF), key + " opening date")
        if q["usage_id"]:
            u = t["usage_history"][q["usage_id"]]
            require(
                u["license_id"] == q["license_id"] and u["classification"] == "UNKNOWN",
                key + " usage exception",
            )
        if q["license_id"]:
            grant = t["assignments"][q["license_id"]]
            require(
                t["entitlements"][grant["entitlement_id"]]["contract_id"]
                == q["contract_id"],
                key + " grant scope",
            )
        if q["term_id"]:
            require(
                t["contract_terms"][q["term_id"]]["contract_id"] == q["contract_id"],
                key + " clause scope",
            )


def documents() -> None:
    from pypdf import PdfReader
    from generate_contracts import LABEL, agreements, render

    expected = {f"CON_{n:03d}.pdf" for n in range(1, 11)}
    require({p.name for p in PDF.glob("*.pdf")} == expected, "PDF inventory")
    for agreement in agreements():
        c, p, s, e, term = agreement
        key = c["contract_id"]
        doc = PdfReader(PDF / f"{key}.pdf", strict=True)
        reference = PdfReader(BytesIO(render(*agreement)))
        require(len(doc.pages) == 2, key + " page count")
        for n, page in enumerate(doc.pages, 1):
            body = page.extract_text()
            require(
                body == reference.pages[n - 1].extract_text(),
                key + " text differs from structured terms",
            )
            required = [
                LABEL,
                key,
                f"Page {n} of 2",
                p["name"],
                *[f"{n}.{i}" for i in range(1, 6)],
            ]
            if n == 1:
                required.extend(
                    [
                        s["name"],
                        e["entitlement_id"],
                        c["start_date"],
                        c["end_date"],
                        c["notice_days"] + " calendar days",
                    ]
                )
            else:
                required.extend([term["sla_id"], term["claim_days"] + " calendar days"])
            require(
                all(x in " ".join(body.split()) for x in required),
                key + " missing citation or term",
            )


def release(t: Rows) -> None:
    # Catch drift in scenario anchors even where a changed row is structurally valid.
    for table, records in build().items():
        for record in records:
            pk = record[next(iter(fields(table)))]
            expected = {k: "" if v is None else str(v) for k, v in record.items()}
            require(
                t[table][pk] == expected, f"{pk} differs from configured seed and date"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv-only",
        action="store_true",
        help="Check only source CSVs with standard Python",
    )
    args = parser.parse_args()
    errors: list[str] = []
    checks: dict[str, str] = {}
    counts: dict[str, int] = {}
    coverage: dict[str, int] = {}
    warnings = []
    tables: Rows = {}

    def check(name: str, fn: Callable[[], None]) -> None:
        try:
            fn()
            checks[name] = "PASS"
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__} {exc}")
            checks[name] = "FAIL"

    def load(table: str) -> None:
        tables[table] = read_table(table)
        counts[table] = len(tables[table])

    check(
        "CSV inventory",
        lambda: require(
            {p.stem for p in CSV.glob("*.csv")} == set(SCHEMA),
            "unexpected or missing CSV",
        ),
    )
    for table in SCHEMA:
        check(table, lambda: load(table))
    if not args.csv_only:
        counts["contract_pdfs"] = len(list(PDF.glob("*.pdf")))
    for name, fn in [
        ("foreign keys", references),
        ("organization and manager hierarchy", organization),
        ("renewal dates, terms and uplift", renewals),
        ("opportunities and approval history", decisions),
        ("value reconciliation and certification", values),
        ("quality case evidence", quality),
        ("dates, commitments and assignments", commercial),
        ("usage and freshness", usage),
        ("spend and allocations", spend),
        ("incident timers and credits", service),
        ("risk linkage", risks),
        ("configured fixture release", release),
    ]:
        check(name, lambda: fn(tables))
    if not args.csv_only:
        check("contract pages and clauses", documents)
        expected = cases()
        all_ids = {k for rows in tables.values() for k in rows}
        seen: set[str] = set()

        def suite_check(suite: str, label: str) -> None:
            path = GOLD / f"{suite}_cases.jsonl"
            items = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
            for item in items:
                key = item["case_id"]
                require(key not in seen, key + " duplicate case")
                seen.add(key)
                require(
                    bool(item["source_ids"]) and set(item["source_ids"]) <= all_ids,
                    key + " orphaned case",
                )
            require(
                items == expected[suite] and len(items) >= 3,
                suite + " golden expectations changed",
            )
            coverage[label] = len(items)

        check(
            "golden inventory",
            lambda: require(
                {p.name for p in GOLD.glob("*.jsonl")}
                == {s + "_cases.jsonl" for s in SUITES},
                "suite inventory",
            ),
        )
        for suite, label in zip(SUITES, USE_CASES, strict=True):
            check(suite + "_cases", lambda: suite_check(suite, label))
        check(
            "nine use cases", lambda: require(len(coverage) == 9, "incomplete coverage")
        )
    if not errors:
        warnings.extend(
            [
                "USE_048 has no reading and USE_054 is stale. Both are UNKNOWN.",
                "EMP_004 retains assignments after departure. Review before action.",
                "CON_003 and CON_008 contain unresolved wording. Require legal review.",
                "RISK_011 duplicates a signal and RISK_012 contradicts one. Preserve both.",
                "Supplier reports on disputed breaches require reconciliation.",
            ]
        )
    report: dict[str, Any] = {
        "reference_date": str(AS_OF),
        "seed": SEED,
        "status": "FAIL" if errors else "PASS",
        "counts": counts,
        "checks": checks,
        "scenario_coverage": coverage,
        "warnings": warnings,
        "errors": errors,
    }
    DATA.mkdir(exist_ok=True)
    if not errors:
        report["totals"] = {
            "csv_rows": sum(len(rows) for rows in tables.values()),
            "net_spend_cents": sum(
                int(r["amount_cents"]) for r in tables["expenditure"].values()
            ),
            "realized_including_certified_cents": sum(
                int(r["realized_cents"]) for r in tables["value_records"].values()
            ),
            "certified_cents": sum(
                int(r["realized_cents"])
                for r in tables["value_records"].values()
                if r["stage"] == "CERTIFIED"
            ),
        }
    if args.csv_only:
        report.pop("scenario_coverage")
    (
        DATA
        / ("csv_validation_report.json" if args.csv_only else "validation_report.json")
    ).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(
        report["status"],
        len(checks),
        "checks,",
        len(warnings),
        "warnings,",
        len(errors),
        "errors",
    )
    for message in errors:
        print(message)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
