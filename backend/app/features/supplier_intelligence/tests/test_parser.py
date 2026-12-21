import pytest

from app.features.supplier_intelligence.parser import (
    parse_supplier_rows,
)


HEADERS = [
    "supplier_id",
    "supplier_name",
    "sku",
    "product_name",
    "unit_price",
    "currency",
    "available_quantity",
    "last_updated",
]


VALID_ROW = [
    "SUP-001",
    "Tech Distributors",
    "DELL-LAT-5550",
    "Dell Latitude 5550",
    "185000",
    "PKR",
    "12",
    "2026-12-21 14:00:00",
]


def test_parse_valid_supplier_row():
    result = parse_supplier_rows([HEADERS, VALID_ROW])

    assert len(result.offers) == 1
    assert len(result.rejected_rows) == 0

    offer = result.offers[0]

    assert offer.supplier_id == "SUP-001"
    assert offer.unit_price == 185000
    assert offer.available_quantity == 12


def test_reject_invalid_price():
    invalid_row = VALID_ROW.copy()
    invalid_row[4] = "invalid-price"

    result = parse_supplier_rows([HEADERS, invalid_row])

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1


def test_reject_negative_quantity():
    invalid_row = VALID_ROW.copy()
    invalid_row[6] = "-5"

    result = parse_supplier_rows([HEADERS, invalid_row])

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1


def test_reject_missing_required_field():
    invalid_row = VALID_ROW.copy()
    invalid_row[1] = ""

    result = parse_supplier_rows([HEADERS, invalid_row])

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1


def test_ignore_empty_rows():
    result = parse_supplier_rows([
        HEADERS,
        VALID_ROW,
        ["", "", "", "", "", "", "", ""],
    ])

    assert len(result.offers) == 1
    assert len(result.rejected_rows) == 0


def test_reject_incorrect_headers():
    incorrect_headers = HEADERS.copy()
    incorrect_headers[0] = "vendor_id"

    with pytest.raises(ValueError):
        parse_supplier_rows([incorrect_headers, VALID_ROW])


def test_report_actual_spreadsheet_row_number():
    invalid_row = VALID_ROW.copy()
    invalid_row[4] = "invalid-price"

    result = parse_supplier_rows([
        HEADERS,
        VALID_ROW,
        invalid_row,
    ])

    assert result.rejected_rows[0].row_number == 3
