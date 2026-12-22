from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from app.features.supplier_intelligence.schemas import (
    SupplierParseResult,
    RejectedSupplierRow,
)

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")

MAX_SUPPLIER_DATA_AGE = timedelta(days=7)


def validate_supplier_offers(
    parsed_result: SupplierParseResult,
    now: datetime | None = None,
) -> SupplierParseResult:

    if now is None:
        now = datetime.now(PAKISTAN_TZ)

    if now.tzinfo is None:
        raise ValueError("Current time must be timezone-aware.")

    now = now.astimezone(PAKISTAN_TZ)

    cutoff_time = now - MAX_SUPPLIER_DATA_AGE

    # Step 1: Identify duplicate supplier-SKU combinations.
    pair_counts = Counter(
        (offer.supplier_id, offer.sku)
        for offer in parsed_result.offers
    )

    validated_result = SupplierParseResult(
        rejected_rows=list(parsed_result.rejected_rows)
    )

    # Step 2: Apply business validation.
    for offer in parsed_result.offers:

        errors = []

        supplier_sku = (
            offer.supplier_id,
            offer.sku,
        )

        if pair_counts[supplier_sku] > 1:
            errors.append(
                "Duplicate supplier and SKU combination."
            )

        if offer.currency != "PKR":
            errors.append(
                "Supplier currency must be PKR."
            )

        last_updated = offer.last_updated

        if last_updated.tzinfo is None:
            last_updated = last_updated.replace(
                tzinfo=PAKISTAN_TZ
            )
        else:
            last_updated = last_updated.astimezone(
                PAKISTAN_TZ
            )

        if last_updated < cutoff_time:
            errors.append(
                "Supplier information is older than 7 days."
            )

        if last_updated > now:
            errors.append(
                "Supplier timestamp cannot be in the future."
            )

        if errors:
            validated_result.rejected_rows.append(
                RejectedSupplierRow(
                    row_number=offer.source_row_number,
                    errors=errors,
                )
            )
        else:
            validated_result.offers.append(offer)

    return validated_result