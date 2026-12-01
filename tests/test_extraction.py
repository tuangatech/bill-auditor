"""Day 3 extraction tests (SDD 6.1, 12.3). Not implemented yet.

Text-layer PDFs only (OCR left the scope on 2026-11-30). Gate: at least 98% field accuracy.
Field mapping and normalization are in SDD 12.3.
"""

import pytest

pytestmark = pytest.mark.skip(reason="Day 3: extraction not implemented yet")


def test_clean_pdf_field_accuracy_at_least_98_percent():
    raise NotImplementedError


def test_text_layer_tables_keep_row_order():
    """Plain text extraction scrambles table rows in A1-A3, B1, B2; rebuild from coordinates."""
    raise NotImplementedError


def test_pdf_without_text_layer_yields_no_lines():
    """A PDF with no text layer extracts nothing, so the audit returns needs_more_documents."""
    raise NotImplementedError
