"""Day 4 contract tests for the deterministic tools (SDD 4.2). Not implemented yet.

Each test names an expectation taken from data/answer_key.json. When the rules exist, replace
the NotImplementedError with a call that runs the tool on the case's extraction and compares the
result with the key. Do not change the expectations to fit the code.
"""

import pytest

pytestmark = pytest.mark.skip(reason="Day 4: deterministic tools not implemented yet")


def test_case_a_duplicate_line():
    """A-F1: lines 7 and 8, high, disputed line 8 only, $260."""
    raise NotImplementedError


def test_case_a_unbundled_components():
    """A-F2: lines 4, 5, 6 against parent 80053 on line 3, high, $310."""
    raise NotImplementedError


def test_case_a_balance_billing_of_denied_lines():
    """A-F4: lines 4, 5, 6, 8, 11, high, $960, not additive with F1 to F3."""
    raise NotImplementedError


def test_case_a_corrected_balance_uses_disputed_lines():
    """Corrected balance 1,243.00 from the disputed lines (never 983.00 from `lines`)."""
    raise NotImplementedError


def test_case_a_must_not_flag_decoys():
    """Lines 2, 3, 9, 10, 12, 13, 14 produce no finding (12 and 13 are multi-unit drugs)."""
    raise NotImplementedError


def test_case_b_has_no_findings():
    """Clean control: no findings, and a non-empty checked_ok list."""
    raise NotImplementedError


def test_n1_same_code_on_two_dates_is_not_a_duplicate():
    raise NotImplementedError


def test_n2_components_without_parent_are_not_unbundled():
    raise NotImplementedError


def test_n3_pr_denial_is_not_balance_billing():
    raise NotImplementedError


def test_time_rule_96361_needs_more_than_45_minutes():
    """A-F3: 45 documented minutes do not support an additional hour (needs beyond 90 total)."""
    raise NotImplementedError


def test_visit_level_difference_is_a_medium_review_item():
    """A-F5: facility 99285 vs documented 99284, medium, no disputed line, no dollar figure."""
    raise NotImplementedError
