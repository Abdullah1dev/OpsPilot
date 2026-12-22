from pydantic import ValidationError

from app.features.supplier_intelligence.schemas import (
    SupplierOffer,
    SupplierParseResult,
    RejectedSupplierRow,
)


EXPECTED_HEADERS = [
    "supplier_id",
    "supplier_name",
    "sku",
    "product_name",
    "unit_price",
    "currency",
    "available_quantity",
    "last_updated",
]


def parse_supplier_rows(
    values: list[list],
) -> SupplierParseResult:
    """
    Convert raw Google Sheets rows into validated supplier offers.
    """

    result = SupplierParseResult()

    # Check whether the spreadsheet contains data.
    if not values:
        raise ValueError("Supplier spreadsheet is empty.")

    # Validate the header row.
    headers = [
        str(header).strip()
        for header in values[0]
    ]

    if headers != EXPECTED_HEADERS:
        raise ValueError(
            "Supplier spreadsheet headers do not match "
            "the expected format."
        )

    # Process supplier records.
    for row_number, row in enumerate(values[1:], start=2):

        # Ignore completely empty rows.
        if not row or all(
            str(value).strip() == "" for value in row
        ):
            continue

        # Reject rows containing more than 8 columns.
        if len(row) > len(EXPECTED_HEADERS):
            result.rejected_rows.append(
                RejectedSupplierRow(
                    row_number=row_number,
                    errors=["Row contains more than 8 columns."],
                )
            )
            continue

        # Google Sheets may omit trailing empty cells.
        normalized_row = row + [""] * (
            len(EXPECTED_HEADERS) - len(row)
        )

        # Convert the row into a dictionary.
        row_data = dict(
            zip(EXPECTED_HEADERS, normalized_row)
        )
        
        row_data["source_row_number"] = row_number
        
        try:
            offer = SupplierOffer.model_validate(row_data)
            result.offers.append(offer)

        except ValidationError as exc:
            errors = [
                f"{'.'.join(str(part) for part in error['loc'])}: "
                f"{error['msg']}"
                for error in exc.errors()
            ]

            result.rejected_rows.append(
                RejectedSupplierRow(
                    row_number=row_number,
                    errors=errors,
                )
            )

    return result
