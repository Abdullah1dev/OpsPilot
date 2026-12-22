from decimal import Decimal

from app.features.supplier_intelligence.schemas import (
    SourcingRequest,
    SourcingResult,
    SupplierParseResult,
    SupplierRecommendation,
    RejectedSupplierRow,
)


def evaluate_supplier_offers(
    request: SourcingRequest,
    parsed_result: SupplierParseResult,
) -> SourcingResult:
    """
    Evaluate validated supplier offers and rank eligible suppliers.
    """

    # Step 1: Calculate the internal stock shortage.
    shortage_quantity = max(
        request.requested_quantity - request.available_quantity,
        0,
    )

    # Step 2: Prepare the result.
    sourcing_result = SourcingResult(
        sku=request.sku,
        requested_quantity=request.requested_quantity,
        internal_available_quantity=request.available_quantity,
        shortage_quantity=shortage_quantity,
        rejected_rows=list(parsed_result.rejected_rows),
    )

    # Step 3: If internal stock is sufficient, no supplier is needed.
    if shortage_quantity == 0:
        return sourcing_result

    # Step 4: Evaluate supplier offers.
    for offer in parsed_result.offers:

        # Only consider the exact requested SKU.
        if offer.sku != request.sku:
            continue

        # A single supplier must cover the entire shortage.
        if offer.available_quantity < shortage_quantity:
            sourcing_result.rejected_rows.append(
                RejectedSupplierRow(
                    row_number=offer.source_row_number,
                    errors=[
                        "Supplier cannot fulfil the entire shortage."
                    ],
                )
            )
            continue

        # Calculate estimated sourcing cost.
        estimated_total_cost = (
            offer.unit_price * shortage_quantity
        )

        recommendation = SupplierRecommendation(
            supplier_id=offer.supplier_id,
            supplier_name=offer.supplier_name,
            sku=offer.sku,
            available_quantity=offer.available_quantity,
            unit_price=offer.unit_price,
            required_quantity=shortage_quantity,
            estimated_total_cost=estimated_total_cost,
            currency="PKR",
        )

        sourcing_result.recommendations.append(
            recommendation
        )

    # Step 5: Rank suppliers by estimated total cost.
    sourcing_result.recommendations.sort(
        key=lambda recommendation: (
            recommendation.estimated_total_cost,
            recommendation.supplier_id,
        )
    )

    return sourcing_result
