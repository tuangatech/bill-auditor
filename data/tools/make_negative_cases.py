"""Build the three negative test cases N1, N2 and N3 (statement + EOB + visit note each).

Usage: python make_negative_cases.py <data_dir> <truth_json_out>
Needs reportlab. All people, providers, plan and amounts are fictional.

N1  same code on two different dates      -> no duplicate finding
N2  panel components billed without parent -> no unbundling finding
N3  PR (non-covered) denial billed to the patient -> no balance_billing_of_denied_lines finding

Every figure is computed here with Decimal and asserted, so the three documents and the
truth file cannot drift apart.
"""
import json
import sys
from decimal import Decimal as D
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

OUT = Path(sys.argv[1])
TRUTH_OUT = Path(sys.argv[2])

GRID = colors.HexColor("#9AA5B5")
HEAD = colors.HexColor("#E4E9F0")
GREY = colors.HexColor("#8A8A8A")
RED = colors.HexColor("#B0102A")

S = lambda name, **kw: ParagraphStyle(name, fontName=kw.pop("font", "Helvetica"), **kw)
BODY = S("body", fontSize=8.5, leading=11)
SMALL = S("small", fontSize=7, leading=9)
CELL = S("cell", fontSize=7.5, leading=9)
CELLB = S("cellb", fontSize=7.5, leading=9, font="Helvetica-Bold")
H1 = S("h1", fontSize=12.5, leading=15, font="Helvetica-Bold")
H2 = S("h2", fontSize=10, leading=13, font="Helvetica-Bold", spaceBefore=10, spaceAfter=4)
TITLE = S("title", fontSize=14, leading=17, font="Helvetica-Bold", alignment=2)
RIGHT = S("right", fontSize=7, leading=9, alignment=2)
RIGHTRED = S("rred", fontSize=8, leading=10, alignment=2, font="Helvetica-Bold", textColor=RED)


def money(x: D) -> str:
    return f"{x:,.2f}"


def paren(x: D) -> str:
    return f"({x:,.2f})"


def footer(label):
    def draw(c, doc):
        c.saveState()
        c.setFont("Helvetica", 6.5)
        c.setFillColor(GREY)
        c.drawString(42, 28, f"SYNTHETIC TEST DOCUMENT - fictional people, providers, plan and amounts. Not a real bill. {label}")
        c.drawRightString(letter[0] - 42, 28, "Page 1")
        c.restoreState()
    return draw


def build(path, label, story):
    doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=42, rightMargin=42, topMargin=42, bottomMargin=48,
                            title=label, author="synthetic")
    doc.build(story, onFirstPage=footer(label), onLaterPages=footer(label))


def header(left_title, left_lines, right_title, right_lines, right_title_style=TITLE):
    left = [Paragraph(left_title, H1)] + [Paragraph(t, SMALL) for t in left_lines]
    right = [Paragraph(right_title, right_title_style)] + [Paragraph(t, RIGHT) if not isinstance(t, tuple) else Paragraph(t[0], RIGHTRED) for t in right_lines]
    t = Table([[left, right]], colWidths=[300, 228])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def kv(rows, widths=(110, 418), bold_keys=True):
    t = Table([[Paragraph(k, CELLB if bold_keys else CELL), Paragraph(v, CELL)] for k, v in rows], colWidths=list(widths))
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return t


def grid(data, widths, right_cols=(), total_row=True, head_rows=1):
    t = Table(data, colWidths=widths)
    st = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("BACKGROUND", (0, 0), (-1, head_rows - 1), HEAD),
          ("FONTNAME", (0, 0), (-1, head_rows - 1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.5),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    for c in right_cols:
        st.append(("ALIGN", (c, 0), (c, -1), "RIGHT"))
    if total_row:
        st += [("LINEABOVE", (0, -1), (-1, -1), 1.2, colors.black), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]
    t.setStyle(TableStyle(st))
    return t


def summary_box(rows, last_bold=True):
    t = Table([[Paragraph(a, S("sb", fontSize=8.5, leading=11)), Paragraph(b, S("sbr", fontSize=8.5, leading=11, alignment=2))] for a, b in rows],
              colWidths=[340, 128])
    st = [("BOX", (0, 0), (-1, -1), 0.4, GRID), ("LINEBELOW", (0, 0), (-1, -2), 0.4, GRID), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
    if last_bold:
        st += [("BACKGROUND", (0, -1), (-1, -1), HEAD), ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold")]
    t.setStyle(TableStyle(st))
    outer = Table([[t]], colWidths=[528])
    outer.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 26)]))
    return outer


def bold_last(rows):
    return [(f"<b>{a}</b>" if i == len(rows) - 1 else a, f"<b>{b}</b>" if i == len(rows) - 1 else b) for i, (a, b) in enumerate(rows)]


# --------------------------------------------------------------------------------------------------
# case definitions. line = (date, code, description, units, charge, allowed, cost_share, remark, pr_amount)
# --------------------------------------------------------------------------------------------------
PATIENT = dict(name="Jordan A. Rivera", dob="03/17/1988", addr=["4821 Magnolia Ridge Drive", "Alpharetta, GA 30009"])
PLAN = dict(payer="Northstar Health Plan", plan="PPO Select 2000", member="NHP-4471-9082-03", group="88213")

CASES = {
    "N1": dict(
        provider="RIVERBEND INTERNAL MEDICINE", paddr=["1180 Riverbend Drive, Suite 210", "Alpharetta, GA 30022", "Billing Office: (555) 010-0233"],
        provider_eob="Riverbend Internal Medicine", pos="11", account="RB-318045", claim="CLM-2026-1006-31877",
        dos="10/06/2026 - 10/20/2026", statement_date="11/02/2026", due="12/02/2026", eob_processed="10/28/2026",
        thanks="Thank you. Your balance reflects two office-visit copays and 20% coinsurance on laboratory tests under your plan.",
        eob_dates=True,
        files=dict(statement="N1_internal_medicine_statement.pdf", eob="N1_insurer_eob.pdf", note="N1_visit_notes.pdf"),
        lines=[
            ("10/06/2026", "99213", "Office/outpatient visit, established, level 3", 1, D("185"), D("98"), D("25"), None, D("0")),
            ("10/06/2026", "85025", "CBC with automated differential", 1, D("55"), D("24"), D("4.80"), None, D("0")),
            ("10/20/2026", "99213", "Office/outpatient visit, established, level 3", 1, D("185"), D("98"), D("25"), None, D("0")),
            ("10/20/2026", "85025", "CBC with automated differential", 1, D("55"), D("24"), D("4.80"), None, D("0")),
        ],
    ),
    "N2": dict(
        provider="LAKESHORE OUTPATIENT LABORATORY", paddr=["300 Lakeshore Court", "Marietta, GA 30062", "Billing Office: (555) 010-0291"],
        provider_eob="Lakeshore Outpatient Laboratory", pos="81", account="LS-551932", claim="CLM-2026-1027-20915",
        dos="10/27/2026", statement_date="11/02/2026", due="12/02/2026", eob_processed="10/30/2026",
        thanks="Thank you. Your balance reflects 20% coinsurance on laboratory tests under your plan.",
        eob_dates=False,
        files=dict(statement="N2_lab_statement.pdf", eob="N2_insurer_eob.pdf", note="N2_lab_order_record.pdf"),
        lines=[
            ("10/27/2026", "82947", "Glucose, quantitative, blood", 1, D("48"), D("8"), D("1.60"), None, D("0")),
            ("10/27/2026", "84520", "Urea nitrogen (BUN), quantitative", 1, D("52"), D("8"), D("1.60"), None, D("0")),
            ("10/27/2026", "82565", "Creatinine, blood", 1, D("55"), D("9"), D("1.80"), None, D("0")),
        ],
    ),
    "N3": dict(
        provider="MAPLE CREEK FAMILY URGENT CARE", paddr=["915 Maple Creek Road, Suite 4", "Roswell, GA 30075", "Billing Office: (555) 010-0177"],
        provider_eob="Maple Creek Family Urgent Care", pos="20", account="MC-207352", claim="CLM-2026-1013-44062",
        dos="10/13/2026", statement_date="10/28/2026", due="11/27/2026", eob_processed="10/20/2026",
        thanks="Thank you. Your balance reflects your urgent care copay and one service that your plan does not cover.",
        eob_dates=False,
        files=dict(statement="N3_urgent_care_statement.pdf", eob="N3_insurer_eob.pdf", note="N3_visit_note.pdf"),
        lines=[
            ("10/13/2026", "99213", "Office/outpatient visit, established, level 3", 1, D("185"), D("98"), D("40"), None, D("0")),
            ("10/13/2026", "99080", "Special report or form (return-to-work form)", 1, D("35"), D("0"), D("0"), "PR-96", D("35")),
        ],
    ),
}


def compute(c):
    """Per-line and total figures; asserts that statement and EOB tie out."""
    rows, tot = [], dict(billed=D(0), allowed=D(0), cost_share=D(0), paid=D(0), owe=D(0), adj=D(0), pr=D(0), co=D(0))
    for n, (date, code, desc, units, charge, allowed, share, remark, pr) in enumerate(c["lines"], 1):
        covered = remark is None
        paid = allowed - share
        owe = share + pr
        adj = (charge - allowed) if covered else D(0)
        assert paid >= 0 and (covered or allowed == 0)
        rows.append(dict(n=n, date=date, code=code, desc=desc, units=units, charge=charge, allowed=allowed, share=share, paid=paid, owe=owe, remark=remark))
        tot["billed"] += charge; tot["allowed"] += allowed; tot["cost_share"] += share; tot["paid"] += paid; tot["owe"] += owe
        tot["adj"] += adj; tot["pr"] += pr
    tot["balance"] = tot["billed"] - tot["paid"] - tot["adj"]
    assert tot["balance"] == tot["owe"], (tot["balance"], tot["owe"])      # statement balance == EOB responsibility
    return rows, tot


def statement(c, rows, tot):
    story = [header(c["provider"], c["paddr"], "ITEMIZED STATEMENT",
                    [f"Statement date: {c['statement_date']}", f"Account number: {c['account']}", f"Payment due: {c['due']}"]), Spacer(1, 12)]
    left = [Paragraph("<b>PATIENT / GUARANTOR</b>", CELL), Paragraph(PATIENT["name"], BODY)] + [Paragraph(a, CELL) for a in PATIENT["addr"]] + [Paragraph(f"DOB: {PATIENT['dob']}", CELL)]
    right = kv([("Date of service", c["dos"]), ("Insurance on file", f"{PLAN['payer']} - {PLAN['plan']}"), ("Member ID", PLAN["member"]), ("Payer claim no.", c["claim"])], widths=(78, 150))
    t = Table([[left, right]], colWidths=[250, 278])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story += [t, Paragraph("Itemized charges", H2)]
    data = [["Ln", "Date", "POS", "CPT/HCPCS", "Description", "Units", "Charges"]]
    data += [[str(r["n"]), r["date"], c["pos"], r["code"], r["desc"], str(r["units"]), money(r["charge"])] for r in rows]
    data.append(["", "", "", "", "TOTAL CHARGES", "", money(tot["billed"])])
    story += [grid(data, [24, 62, 34, 62, 262, 36, 48], right_cols=(5, 6)), Spacer(1, 4),
              Paragraph("Charges shown are the provider's standard charges before insurance. POS = place of service code. Questions about this statement: see phone number above.", SMALL),
              Paragraph("Account summary", H2)]
    story.append(summary_box(bold_last([("Total charges", money(tot["billed"])), (f"Insurance payments ({PLAN['payer']})", paren(tot["paid"])),
                                        ("Contractual adjustments", paren(tot["adj"])), ("Other adjustments", "0.00"), ("PATIENT BALANCE DUE", money(tot["balance"]))])))
    story += [Spacer(1, 8), Paragraph(c["thanks"], BODY), Spacer(1, 14)]
    rem = Table([[[Paragraph("<b>REMITTANCE - detach and return with payment</b>", CELL),
                   Spacer(1, 4),
                   Table([[[Paragraph(f"Account: {c['account']}", CELL), Paragraph(f"Patient: {PATIENT['name']}", CELL), Paragraph(f"Amount due: ${money(tot['balance'])}", CELL), Paragraph(f"Due: {c['due']}", CELL)],
                           [Paragraph("Make checks payable to:", CELL), Paragraph(f"<b>{c['provider'].title()}</b>", CELL), Paragraph("Attn: Patient Accounts", CELL), Paragraph(f"{c['paddr'][0]}, {c['paddr'][1]}", CELL)]]],
                         colWidths=[230, 290])]]], colWidths=[528])
    rem.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.black, None, (3, 2))]))
    story.append(rem)
    build(OUT / c["files"]["statement"], "Itemized statement", story)


def eob(c, rows, tot):
    story = [header("NORTHSTAR HEALTH PLAN", ["Member Services: (555) 010-0100", "PO Box 0000, Claims Dept, Columbus, OH 43201"], "EXPLANATION OF BENEFITS",
                    [("THIS IS NOT A BILL",), f"Processed: {c['eob_processed']}"]), Spacer(1, 10)]
    story.append(kv([("Member", f"{PATIENT['name']} (DOB {PATIENT['dob']})"), ("Member ID / Group", f"{PLAN['member']} / {PLAN['group']}"),
                     ("Plan", f"{PLAN['plan']} (in-network benefits applied)"), ("Provider", f"{c['provider_eob']} (participating)"),
                     ("Date of service", c["dos"]), ("Claim number", c["claim"])], widths=(110, 418)))
    story.append(Paragraph("Claim detail", H2))
    if c["eob_dates"]:
        head = ["Ln", "Date", "Service", "Billed", "Allowed", "Deductible", "Coinsur./Copay", "Plan paid", "You owe", "Remark"]
        widths = [20, 52, 128, 40, 40, 46, 50, 42, 40, 40]; right_cols = range(3, 9)
    else:
        head = ["Ln", "Service", "Billed", "Allowed", "Deductible", "Coinsur./Copay", "Plan paid", "You owe", "Remark"]
        widths = [20, 170, 46, 46, 52, 56, 46, 46, 46]; right_cols = range(2, 8)
    data = [head]
    for r in rows:
        svc = Paragraph(f"<b>{r['code']}</b> {r['desc']}", CELL)
        vals = [money(r["billed"] if False else r["charge"]), money(r["allowed"]), "0.00", money(r["share"]), money(r["paid"]), money(r["owe"])]
        data.append([str(r["n"])] + ([r["date"]] if c["eob_dates"] else []) + [svc] + vals + [r["remark"] or ""])
    pad = [""] * (2 if c["eob_dates"] else 1)
    data.append(["", *pad[:-1], "TOTALS", money(tot["billed"]), money(tot["allowed"]), "0.00", money(tot["cost_share"]), money(tot["paid"]), money(tot["owe"]), ""] if not c["eob_dates"]
                else ["", "", "TOTALS", money(tot["billed"]), money(tot["allowed"]), "0.00", money(tot["cost_share"]), money(tot["paid"]), money(tot["owe"]), ""])
    story.append(grid(data, widths, right_cols=right_cols))
    if tot["pr"] > 0:
        story += [Paragraph("Remark codes", H2),
                  Paragraph("PR-96 - Non-covered charge(s). Patient responsibility (group code PR): this service is not a covered benefit and the member may be billed for it.", SMALL)]
    story.append(Paragraph("Your responsibility", H2))
    rows_box = [("Total billed by provider", money(tot["billed"])), ("Plan allowed amount", money(tot["allowed"]))]
    if tot["pr"] > 0:
        rows_box += [("Not covered by plan, your responsibility (PR)", money(tot["pr"])), ("Denied lines, provider liability (CO)", "0.00")]
    else:
        rows_box += [("Amount not covered (denied lines, provider liability)", "0.00")]
    rows_box += [("Plan paid to provider", money(tot["paid"])), ("YOUR TOTAL RESPONSIBILITY", money(tot["owe"]))]
    story.append(summary_box(bold_last(rows_box)))
    story += [Spacer(1, 8), Paragraph("<b>Appeal rights.</b> If you disagree with how this claim was processed you may request a review within 180 days of the processed date above. Call Member Services or write to the address above and include the claim number.", SMALL)]
    build(OUT / c["files"]["eob"], "Explanation of Benefits", story)


NOTES = {
    "N1": dict(
        title="RIVERBEND INTERNAL MEDICINE", sub="Visit Notes (two visits)", clinician="A. Patel, MD (fictional)",
        sections=[
            ("Visit 1 - 10/06/2026", "Fatigue for three weeks, no fever, no weight change. Vitals stable, no acute distress. CBC with differential drawn in the office at 09:40 (one draw), resulted 10:12: WBC 6.9, Hgb 13.8, Plt 244 - within normal limits. Plan: sleep and diet review, recheck in two weeks. Visit level: 99213 (established patient)."),
            ("Visit 2 - 10/20/2026", "Fatigue improving. Repeat CBC with differential drawn at 09:35 (one draw) to confirm the first result was stable, resulted 10:05: WBC 7.1, Hgb 14.0, Plt 238 - within normal limits. Plan: no further testing, return as needed. Visit level: 99213 (established patient)."),
        ]),
    "N2": dict(
        title="LAKESHORE OUTPATIENT LABORATORY", sub="Laboratory Order and Collection Record", clinician="Ordering provider: S. Brandt, NP (fictional)",
        sections=[
            ("Tests ordered (individually)", "Glucose, quantitative; urea nitrogen (BUN); creatinine. A comprehensive metabolic panel was not ordered. Reason: routine monitoring."),
            ("Collection", "One venipuncture at 08:20, fasting 12 hours. Results released 09:50."),
            ("Results", "Glucose 94, BUN 15, creatinine 0.8 - all within normal limits."),
        ]),
    "N3": dict(
        title="MAPLE CREEK FAMILY URGENT CARE", sub="Visit Note", clinician="T. Nguyen, NP (fictional)",
        sections=[
            ("Reason for visit", "Cough and congestion for five days, temperature 99.8 F. No shortness of breath."),
            ("Exam and assessment", "Lungs clear, mild nasal congestion. Viral upper respiratory infection. Supportive care, fluids and rest; return if symptoms worsen. Visit level: 99213 (established patient)."),
            ("Forms", "At the patient's request, a return-to-work form for their employer was completed and signed (special report)."),
        ]),
}


def note(key, c):
    n = NOTES[key]
    story = [Paragraph(n["title"], H1), Spacer(1, 4), Paragraph(n["sub"], H2)]
    story.append(kv([("Patient", f"{PATIENT['name']}, DOB {PATIENT['dob']}"), ("Account", c["account"]), ("Date of service", c["dos"]), ("Clinician", n["clinician"])], widths=(110, 418)))
    for head, text in n["sections"]:
        story += [Paragraph(head, H2), Paragraph(text, BODY)]
    build(OUT / c["files"]["note"], n["sub"], story)


def truth(key, c, rows, tot):
    lines = []
    for r in rows:
        ln = dict(line=r["n"], rev="", code=r["code"], description=r["desc"], units=r["units"], charge=float(r["charge"]),
                  plan_allowed=float(r["allowed"]), denial=r["remark"], patient_owes_per_eob=float(r["owe"]))
        if key == "N1":
            ln["date"] = r["date"]
        lines.append(ln)
    return dict(patient=PATIENT["name"], account=c["account"], date_of_service=c["dos"], payer=PLAN["payer"], claim_number=c["claim"],
                total_charges=float(tot["billed"]), insurance_payment=float(tot["paid"]), contractual_adjustments=float(tot["adj"]),
                statement_balance_due=float(tot["balance"]), eob_patient_responsibility=float(tot["owe"]), lines=lines)


all_truth = {}
for key, c in CASES.items():
    rows, tot = compute(c)
    statement(c, rows, tot)
    eob(c, rows, tot)
    note(key, c)
    all_truth[key] = truth(key, c, rows, tot)
    print(key, {k: str(v) for k, v in tot.items()})
TRUTH_OUT.write_text(json.dumps(all_truth, indent=2), encoding="utf-8")
print("done")
