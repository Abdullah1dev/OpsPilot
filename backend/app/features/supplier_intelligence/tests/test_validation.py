from datetime import datetime
from zoneinfo import ZoneInfo

from app.features.supplier_intelligence.parser import (
    parse_supplier_rows,
)
from app.features.supplier_intelligence.validation import (
    validate_supplier_offers,
)

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")

NOW = datetime(
    2026, 12, 22, 12, 0, 0,
    tzinfo=PAKISTAN_TZ,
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
    "2026-12-20 14:00:00",
]


def create_parsed_result(*rows):
    return parse_supplier_rows([
        HEADERS,
        *rows,
    ])


def test_accept_fresh_pkr_offer():
    parsed = create_parsed_result(VALID_ROW)

    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 1
    assert len(result.rejected_rows) == 0


def test_reject_non_pkr_offer():
    row = VALID_ROW.copy()
    row[5] = "USD"

    parsed = create_parsed_result(row)
    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1
    assert "PKR" in result.rejected_rows[0].errors[0]


def test_reject_stale_supplier_offer():
    row = VALID_ROW.copy()
    row[7] = "2026-12-14 10:00:00"

    parsed = create_parsed_result(row)
    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1
    assert any(
        "older than 7 days" in error
        for error in result.rejected_rows[0].errors
    )


def test_reject_future_supplier_timestamp():
    row = VALID_ROW.copy()
    row[7] = "2026-12-23 10:00:00"

    parsed = create_parsed_result(row)
    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 1
    assert any(
        "future" in error
        for error in result.rejected_rows[0].errors
    )


def test_reject_all_duplicate_supplier_sku_records():
    first_row = VALID_ROW.copy()

    second_row = VALID_ROW.copy()
    second_row[4] = "180000"

    parsed = create_parsed_result(
        first_row,
        second_row,
    )

    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 0
    assert len(result.rejected_rows) == 2

    rejected_row_numbers = {
        row.row_number
        for row in result.rejected_rows
    }

    assert rejected_row_numbers == {2, 3}


def test_accept_same_sku_from_different_suppliers():
    first_row = VALID_ROW.copy()

    second_row = VALID_ROW.copy()
    second_row[0] = "SUP-002"
    second_row[1] = "Laptop House"

    parsed = create_parsed_result(
        first_row,
        second_row,
    )

    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 2
    assert len(result.rejected_rows) == 0


def test_naive_timestamp_is_interpreted_as_pakistan_time():
    parsed = create_parsed_result(VALID_ROW)

    result = validate_supplier_offers(parsed, now=NOW)

    assert len(result.offers) == 1
    assert result.offers[0].source_row_number == 2
