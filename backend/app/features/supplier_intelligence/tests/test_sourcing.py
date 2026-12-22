from decimal import Decimal

from app.features.supplier_intelligence.schemas import (
    SourcingRequest,
    SupplierOffer,
    SupplierParseResult,
)
from app.features.supplier_intelligence.sourcing import (
    evaluate_supplier_offers,
)


def create_offer(
    supplier_id,
    sku,
    quantity,
    price,
    row_number,
):
    return SupplierOffer(
        source_row_number=row_number,
        supplier_id=supplier_id,
        supplier_name=f"Supplier {supplier_id}",
        sku=sku,
        product_name="Dell Latitude 5550",
        unit_price=Decimal(str(price)),
        currency="PKR",
        available_quantity=quantity,
        last_updated="2026-12-22 10:00:00",
    )


def create_request(
    requested_quantity=25,
    available_quantity=15,
):
    return SourcingRequest(
        sku="DELL-LAT-5550",
        requested_quantity=requested_quantity,
        available_quantity=available_quantity,
    )


def test_calculate_shortage():
    result = evaluate_supplier_offers(
        create_request(25, 15),
        SupplierParseResult(),
    )

    assert result.shortage_quantity == 10


def test_no_shortage_when_internal_stock_is_sufficient():
    result = evaluate_supplier_offers(
        create_request(10, 15),
        SupplierParseResult(),
    )

    assert result.shortage_quantity == 0
    assert result.recommendations == []


def test_exclude_supplier_that_cannot_cover_shortage():
    offer = create_offer(
        "SUP-001",
        "DELL-LAT-5550",
        4,
        180000,
        2,
    )

    result = evaluate_supplier_offers(
        create_request(),
        SupplierParseResult(offers=[offer]),
    )

    assert result.recommendations == []
    assert len(result.rejected_rows) == 1


def test_only_exact_sku_is_matched():
    offer = create_offer(
        "SUP-001",
        "SAM-001",
        20,
        95000,
        2,
    )

    result = evaluate_supplier_offers(
        create_request(),
        SupplierParseResult(offers=[offer]),
    )

    assert result.recommendations == []


def test_calculate_estimated_total_cost():
    offer = create_offer(
        "SUP-001",
        "DELL-LAT-5550",
        12,
        185000,
        2,
    )

    result = evaluate_supplier_offers(
        create_request(),
        SupplierParseResult(offers=[offer]),
    )

    assert result.recommendations[0].estimated_total_cost == Decimal(
        "1850000"
    )


def test_rank_suppliers_by_estimated_cost():
    offers = [
        create_offer(
            "SUP-001", "DELL-LAT-5550", 12, 185000, 2
        ),
        create_offer(
            "SUP-002", "DELL-LAT-5550", 20, 190000, 3
        ),
        create_offer(
            "SUP-003", "DELL-LAT-5550", 15, 180000, 4
        ),
    ]

    result = evaluate_supplier_offers(
        create_request(),
        SupplierParseResult(offers=offers),
    )

    assert [
        recommendation.supplier_id
        for recommendation in result.recommendations
    ] == ["SUP-003", "SUP-001", "SUP-002"]


def test_reject_all_insufficient_suppliers():
    offers = [
        create_offer(
            "SUP-001", "DELL-LAT-5550", 4, 180000, 2
        ),
        create_offer(
            "SUP-002", "DELL-LAT-5550", 8, 190000, 3
        ),
    ]

    result = evaluate_supplier_offers(
        create_request(),
        SupplierParseResult(offers=offers),
    )

    assert result.recommendations == []
    assert len(result.rejected_rows) == 2
