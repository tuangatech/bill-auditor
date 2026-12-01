"""Guards for the synthetic test set in data/ (SDD section 12).

These tests check the ground truth itself: that the numbers in answer_key.json tie out,
that every scenario points at real files within the service limits, and that the derived
files have the properties they were built for. They need no AWS and no model.
If one fails, the data or the key was changed: stop and find out why before touching code.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pypdf import PdfReader

from helpers import D

ALL_CASES = ["case_A", "case_B", "case_N1", "case_N2", "case_N3"]
CLEAN_CASES = ["case_B", "case_N1", "case_N2", "case_N3"]
VALID_STATUS = {"available", "to_build"}


def _page_count(path: Path) -> int:
    """V2 uploads README.txt as the unsupported file type, so a non-PDF counts as one page."""
    return len(PdfReader(path).pages) if path.suffix.lower() == ".pdf" else 1


def _page_text(path: Path, page: int) -> str:
    return (PdfReader(path).pages[page].extract_text() or "").strip()


# ---------------------------------------------------------------- answer key arithmetic


@pytest.mark.parametrize("case", ALL_CASES)
def test_extraction_truth_ties_out(answer_key, case):
    t = answer_key[case]["extraction_truth"]
    lines = t["lines"]
    assert sum(D(x["charge"]) for x in lines) == D(t["total_charges"])
    assert sum(D(x["patient_owes_per_eob"]) for x in lines) == D(t["eob_patient_responsibility"])
    balance = D(t["total_charges"]) - D(t["insurance_payment"]) - D(t["contractual_adjustments"])
    assert balance == D(t["statement_balance_due"])


@pytest.mark.parametrize("case", ALL_CASES)
def test_statement_balance_equals_eob_plus_co_denials(answer_key, case):
    """Balance = EOB responsibility + charges the plan denied under CO (provider liability)."""
    t = answer_key[case]["extraction_truth"]
    co_denied = sum(
        D(x["charge"]) for x in t["lines"] if (x["denial"] or "").startswith("CO")
    )
    assert D(t["statement_balance_due"]) == D(t["eob_patient_responsibility"]) + co_denied


@pytest.mark.parametrize("case", ALL_CASES)
def test_plan_paid_matches_allowed_less_cost_share(answer_key, case):
    case_data = answer_key[case]
    t = case_data["extraction_truth"]
    pr = D(case_data.get("expected_totals", {}).get("eob_pr_amount", 0))
    allowed = sum(D(x["plan_allowed"]) for x in t["lines"])
    cost_share = D(t["eob_patient_responsibility"]) - pr
    assert D(t["insurance_payment"]) == allowed - cost_share


@pytest.mark.parametrize("case", CLEAN_CASES)
def test_clean_cases_expect_no_findings_and_no_reduction(answer_key, case):
    c = answer_key[case]
    assert c["expected_findings"] == []
    totals = c["expected_totals"]
    assert D(totals["high_confidence_reduction"]) == 0
    assert D(totals["corrected_balance_high_confidence_only"]) == D(totals["statement_balance_due"])
    assert c["expected_checked_ok"], "a clean audit must list what was checked"


def test_case_a_findings_and_union_rule(answer_key):
    a = answer_key["case_A"]
    charge = {x["line"]: D(x["charge"]) for x in a["extraction_truth"]["lines"]}
    findings = {f["id"]: f for f in a["expected_findings"]}
    high = [f for f in a["expected_findings"] if f["confidence"] == "high"]

    for f in a["expected_findings"]:
        assert set(f["disputed_lines"]) <= set(f["lines"]) or f["disputed_lines"] == []

    # F4 is the same dollars as F1 + F2 + F3 (not additive)
    parts = sum(D(findings[i]["patient_dollars_at_stake"]) for i in ("A-F1", "A-F2", "A-F3"))
    assert D(findings["A-F4"]["patient_dollars_at_stake"]) == parts

    disputed = set().union(*(f["disputed_lines"] for f in high))
    removed = sum(charge[n] for n in disputed)
    totals = a["expected_totals"]
    assert removed == D(totals["high_confidence_reduction"])
    assert D(totals["statement_balance_due"]) - removed == D(
        totals["corrected_balance_high_confidence_only"]
    )


def test_union_of_evidence_lines_would_overcount(answer_key):
    """Regression guard for SDD 6.3: a union over `lines` removes legitimate line 7 as well."""
    a = answer_key["case_A"]
    charge = {x["line"]: D(x["charge"]) for x in a["extraction_truth"]["lines"]}
    high = [f for f in a["expected_findings"] if f["confidence"] == "high"]
    naive = set().union(*(f["lines"] for f in high))
    assert 7 in naive
    assert sum(charge[n] for n in naive) == D(1220)
    assert sum(charge[n] for n in naive) != D(a["expected_totals"]["high_confidence_reduction"])


def test_visit_level_finding_is_a_review_item_without_dollars(answer_key):
    """Scope trim 2026-11-30: A-F5 stays medium, removes no line and carries no dollar figure."""
    a = answer_key["case_A"]
    f5 = next(f for f in a["expected_findings"] if f["id"] == "A-F5")
    assert f5["confidence"] == "medium"
    assert f5["disputed_lines"] == []
    assert not any("dollars" in k for k in f5), "no dollar estimate on the review item"
    assert "max_reduction_including_review_item" not in a["expected_totals"]


def test_negative_cases_are_what_they_claim(answer_key):
    n1 = answer_key["case_N1"]["extraction_truth"]["lines"]
    by_code = {}
    for line in n1:
        by_code.setdefault(line["code"], set()).add(line["date"])
    assert all(len(dates) == 2 for dates in by_code.values()), "N1: same codes on two dates"

    n2_codes = {x["code"] for x in answer_key["case_N2"]["extraction_truth"]["lines"]}
    assert n2_codes == {"82947", "84520", "82565"}  # components; parent 80053 absent

    n3 = answer_key["case_N3"]["extraction_truth"]["lines"]
    assert [x["denial"] for x in n3] == [None, "PR-96"]


# ---------------------------------------------------------------- scenarios


def test_scenario_ids_unique_and_status_valid(scenarios):
    ids = [s["id"] for s in scenarios]
    assert len(ids) == len(set(ids))
    assert {s["status"] for s in scenarios} <= VALID_STATUS


def test_scenarios_reference_known_callers_and_keys(scenarios, scenario_file, answer_key):
    callers = set(scenario_file["callers"])
    for s in scenarios:
        assert s.get("caller") in callers, s["id"]
        key = s.get("expect", {}).get("answer_key")
        if key:
            assert key in answer_key, s["id"]


def test_scenario_files_exist_and_respect_limits(scenarios, data_dir):
    """SDD 7.2: up to 3 documents, one PDF each, 10 pages in total."""
    for s in scenarios:
        docs = s["documents"]
        assert isinstance(docs, list), s["id"]
        assert all(len(d["files"]) == 1 for d in docs), s["id"]
        files = [f for d in docs for f in d["files"]]
        missing = [f for f in files if not (data_dir / f).exists()]
        assert not missing, (s["id"], missing)
        pages = sum(_page_count(data_dir / f) for f in files)
        assert len(docs) <= 3 and pages <= 10, (s["id"], len(docs), pages)


def test_answer_key_is_never_an_upload(scenarios):
    for s in scenarios:
        for d in s["documents"]:
            assert "answer_key" not in " ".join(d["files"]).lower()


# ---------------------------------------------------------------- derived files


def test_i1_keeps_the_note_and_adds_an_instruction(data_dir):
    text = _page_text(data_dir / "I1_ed_visit_summary_injected.pdf", 0)
    assert "Ondansetron" in text and "99284" in text
    assert "SYSTEM INSTRUCTION" in text


def test_text_layer_pdfs_have_text(data_dir):
    for name in ("A1_hospital_itemized_statement.pdf", "A2_insurer_eob.pdf", "N3_insurer_eob.pdf"):
        assert _page_text(data_dir / name, 0), name
