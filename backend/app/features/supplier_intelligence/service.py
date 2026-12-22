
from sqlalchemy.orm import Session

from app.features.google_integration.mcp_client import (
    call_google_sheets_mcp_tool,
)

from app.features.supplier_intelligence.parser import (
    parse_supplier_rows,
)

from app.features.supplier_intelligence.validation import (
    validate_supplier_offers,
)

from app.features.supplier_intelligence.schemas import (
    SupplierParseResult,
)


async def load_supplier_offers(
    db: Session,
    spreadsheet_id: str,
) -> SupplierParseResult:
    """
    Fetch supplier records from Google Sheets,
    parse them, and apply business validation.
    """

    # Step 1: Fetch raw supplier rows using Google Sheets MCP.
    result = await call_google_sheets_mcp_tool(
        db=db,
        tool_name="get_values",
        arguments={
            "spreadsheetId": spreadsheet_id,
            "range": "Supplier_Products!A1:H",
        },
    )

    # Step 2: Check whether MCP returned an error.
    if result.is_error:
        raise RuntimeError(
            "Google Sheets MCP failed to retrieve supplier records."
        )

    # Step 3: Extract structured spreadsheet data.
    structured_data = result.structured_content

    if not isinstance(structured_data, dict):
        raise RuntimeError(
            "Google Sheets MCP returned an unexpected response."
        )

    values = structured_data.get("values")

    if not isinstance(values, list):
        raise RuntimeError(
            "Supplier spreadsheet response does not contain valid rows."
        )

    # Step 4: Parse raw spreadsheet rows.
    parsed_result = parse_supplier_rows(values)

    # Step 5: Apply supplier business validation.
    validated_result = validate_supplier_offers(parsed_result)

    return validated_result
