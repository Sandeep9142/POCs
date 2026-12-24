"""Typeset deterministic two-page agreements from the source tables."""

from io import BytesIO
from typing import Iterator
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas
from generate_data import PDF, index, read_rows, month_end

LABEL = "SYNTHETIC CONTRACT — FOR DEVELOPMENT AND TESTING ONLY"
NAVY = "#152D45"
TEAL = "#096E68"
INK = "#273E50"
WIDTH, HEIGHT = A4
LEFT = 46
RIGHT = WIDTH - LEFT
SPAN = RIGHT - LEFT
Record = dict[str, str]


def money(cents: int) -> str:
    return f"USD {cents//100:,}.{cents%100:02d}"


def percent(bps: str) -> str:
    return f"{int(bps)//100}.{int(bps)%100:02d}%"


def agreements() -> Iterator[tuple[Record, ...]]:
    products = index("products")
    vendors = index("vendors")
    terms = {r["contract_id"]: r for r in read_rows("sla_terms")}
    ent = {r["contract_id"]: r for r in read_rows("entitlements")}
    for c in read_rows("contracts"):
        p = products[c["product_id"]]
        key = c["contract_id"]
        yield c, p, vendors[p["supplier_id"]], ent[key], terms[key]


def render(c: Record, p: Record, s: Record, e: Record, t: Record) -> bytes:
    buf = BytesIO()
    doc = Canvas(buf, pagesize=A4, invariant=1, pageCompression=1)
    doc.setTitle(f"{c['contract_id']} | {p['name']} subscription agreement")
    doc.setAuthor("TVO synthetic fixtures")
    key = c["contract_id"]
    fee = money(int(e["purchased"]) * int(e["seat_month_cents"]))
    price = money(int(e["seat_month_cents"]))

    def line(
        x: float,
        y: float,
        content: str,
        size: float = 10,
        color: str = INK,
        bold: bool = False,
        right: bool = False,
    ) -> None:
        doc.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        doc.setFillColor(HexColor(color))
        (doc.drawRightString if right else doc.drawString)(x, HEIGHT - y, content)

    def band(y: float, height: float, color: str) -> None:
        doc.setFillColor(HexColor(color))
        doc.rect(LEFT, HEIGHT - y - height, SPAN, height, fill=1, stroke=0)

    def frame(page: int, title: str, subtitle: str) -> None:
        band(31, 3, TEAL)
        line(LEFT, 56, "TVO    /    SOFTWARE SUBSCRIPTION", 9, TEAL, True)
        line(RIGHT, 56, c["contract_id"] + "     /     REV 01", 9, NAVY, True, True)
        line(LEFT, 104, title, 26, NAVY, True)
        line(LEFT, 131, subtitle, 12, INK)
        band(768, 1, "#ADC5C6")
        line(LEFT, 792, LABEL, 8, TEAL, True)
        line(RIGHT, 792, f"Page {page} of 2", 9, NAVY, True, True)

    def section(y: float, number: str, title: str, body: str) -> float:
        line(LEFT, y, number, 12, TEAL, True)
        line(LEFT + 38, y, title, 13, NAVY, True)
        for j, paragraph in enumerate(
            simpleSplit(body, "Helvetica", 10.7, SPAN - 39), 1
        ):
            line(LEFT + 38, y + 6 + 16 * j, paragraph, 10.7)
        return y + 6 + 16 * j + 36

    def table(headers: list[str], rows: list[list[str]], offsets: list[int]) -> None:
        for i, row in enumerate([headers, *rows]):
            y = 157 + i * 30
            band(y, 30, NAVY if i == 0 else ("#E9F3F2" if i % 2 else "#F3F6F8"))
            for x, content in zip(offsets, row, strict=True):
                line(
                    LEFT + x, y + 19, content, 9.5, "#FFFFFF" if i == 0 else INK, i == 0
                )

    frame(
        1,
        "Subscription agreement",
        f"{s['name']}   /   {p['name']}   /   {p['product_id']}",
    )
    table(
        ["Subscription term", "Seats", "Monthly unit fee", "Monthly fee"],
        [[f"{c['start_date']} to {c['end_date']}", e["purchased"], price, fee]],
        [12, 191, 251, 384],
    )
    y = section(
        257,
        "1.1",
        "Parties and service",
        f"{s['name']} (Supplier) grants Halcyon Vale Works (Customer) access to {p['name']} during the inclusive term above. The Customer administrator shall reconcile the named user register at each month end.",
    )
    restriction = (
        "Reassignment is prohibited during the term."
        if e["reassignment"] == "LOCKED"
        else "Remove the prior grant before reassignment."
    )
    billing = (
        "Billed annually in advance."
        if c["billing_cycle"] == "ANNUAL"
        else "Billed monthly in advance."
    )
    if key == "CON_004":
        billing += f" A 10% discount applied through {month_end(6)}."
    if key in ("CON_005", "CON_009"):
        billing += " Maintenance is 10% of the fee."
    y = section(
        y,
        "1.2",
        "Entitlement and payment",
        f"Schedule {e['entitlement_id']} covers {e['purchased']} named seats. The renewal minimum is {e['minimum']} seats. {restriction} {billing} Payment due in 30 days. No mid-term seat reductions.",
    )
    renewal = (
        "The subscription renews automatically for 12 months unless either party gives written notice of nonrenewal"
        if c["auto_renew"] == "1"
        else "The subscription ends without automatic renewal. To continue, both parties must sign an extension and give written confirmation"
    )
    channel = (
        "Delivery shall follow the usual channel, which the parties have yet to designate."
        if c["review_clause"] == "NOTICE_CHANNEL"
        else "Send the notice to the counterparty through the contract portal and retain the receipt."
    )
    y = section(
        y,
        "1.3",
        "Renewal and notice",
        f"{renewal} at least {c['notice_days']} calendar days before expiry. {channel} The renewal unit rate increases by {percent(c['uplift_bps'])} unless amended in writing.",
    )
    y = section(
        y,
        "1.4",
        "Termination and transition",
        "Either party may terminate for material breach remaining uncured 30 days after written notice. Supplier shall enable export in a documented format before access closes. Accrued claims survive through the filing window in section 2.3.",
    )
    deletion = (
        "The deletion window remains to be agreed."
        if c["review_clause"] == "DELETION_WINDOW"
        else "Delete residual copies within 30 days of exit and attest completion."
    )
    control = (
        "Validated GxP use requires documented change control."
        if p["gxp"] == "1"
        else "Use in a validated GxP process is outside scope."
    )
    y = section(
        y,
        "1.5",
        "Compliance and records",
        f"{control} Restrict access by role, encrypt transfers and retain access logs for review. {deletion}",
    )
    if y - 36 > 750:
        raise ValueError("Commercial clauses overflow")
    doc.showPage()
    frame(
        2,
        "Service level schedule",
        f"{p['name']}   /   {t['sla_id']}   /   Monthly service fee {fee}",
    )
    table(
        ["Priority", "Initial response", "Resolution"],
        [
            [
                level.upper(),
                t[level + "_response_min"] + " minutes",
                t[level + "_resolution_min"] + " minutes",
            ]
            for level in ("p1", "p2")
        ],
        [12, 171, 356],
    )
    y = section(
        285,
        "2.1",
        "Measurement",
        "P1 indicates loss of service. P2 indicates degraded service. Measure elapsed minutes from ticket creation to first response and separately to resolution, continuously including weekends. A duration above either target is one breach per ticket. Equality meets the target.",
    )
    y = section(
        y,
        "2.2",
        "Service credit and monthly ceiling",
        f"Each eligible ticket earns {percent(t['credit_bps'])} of the monthly fee for the affected subscription. Total credits may not exceed {percent(t['cap_bps'])} of that fee per resolution month. Allocate in ascending incident ID order within that month. Round each amount and the ceiling to the nearest cent, halves up.",
    )
    y = section(
        y,
        "2.3",
        "Claim procedure",
        f"Submit the incident ID, measured times and requested credit via the service portal within {t['claim_days']} calendar days after resolution, including the final day. Late claims lapse. Supplier shall acknowledge within five business days and apply accepted amounts to the next invoice or issue a refund.",
    )
    y = section(
        y,
        "2.4",
        "Exclusions and disputes",
        "Exclude only tickets caused by maintenance approved in writing before the window. Keep the approval with the incident. Where Supplier reports compliance but measured times indicate breach, preserve both records for joint review before filing. The filing deadline still applies.",
    )
    y = section(
        y,
        "2.5",
        "Evidence retention",
        "Supplier shall provide a monthly performance extract with ticket identifiers and timestamps. Both parties shall preserve supporting records for twelve months and make them available for authorized review.",
    )
    if y - 36 > 750:
        raise ValueError("SLA clauses overflow")
    doc.showPage()
    doc.save()
    return buf.getvalue()


def main() -> None:
    PDF.mkdir(parents=True, exist_ok=True)
    for agreement in agreements():
        path = PDF / (agreement[0]["contract_id"] + ".pdf")
        path.write_bytes(render(*agreement))
        print(path.name)


if __name__ == "__main__":
    main()
