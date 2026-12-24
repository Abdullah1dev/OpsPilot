from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.auth.models import User
from app.features.inventory.service import get_inventory
from app.features.supplier_intelligence.service import load_supplier_offers
from app.features.supplier_intelligence.schemas import (
    SourcingRequest,
    SourcingResult,
    SupplierParseResult,
)
from app.features.supplier_intelligence.sourcing import (
    evaluate_supplier_offers,
)


async def get_supplier_recommendations(
    db: Session,
    current_user: User,
    sku: str,
    requested_quantity: int,
) -> SourcingResult:

    if requested_quantity <= 0:
        raise ValueError("Requested quantity must be greater than zero.")

    sku = sku.strip()

    if not sku:
        raise ValueError("SKU cannot be empty.")

    # Step 1: Retrieve internal inventory.
    inventory = get_inventory(
        db=db,
        current_user=current_user,
        sku=sku,
    )

    # Step 2: Build the sourcing request using trusted inventory data.
    sourcing_request = SourcingRequest(
        sku=inventory.sku,
        requested_quantity=requested_quantity,
        available_quantity=inventory.quantity_available,
    )

    # Step 3: Skip Google Sheets if internal stock is sufficient.
    if inventory.quantity_available >= requested_quantity:
        return evaluate_supplier_offers(
            request=sourcing_request,
            parsed_result=SupplierParseResult(),
        )

    # Step 4: Retrieve supplier data when a shortage exists.
    spreadsheet_id = settings.google_supplier_spreadsheet_id

    if not spreadsheet_id:
        raise RuntimeError(
            "Google supplier spreadsheet ID is not configured."
        )

    supplier_data = await load_supplier_offers(
        db=db,
        spreadsheet_id=spreadsheet_id,
    )

    # Step 5: Evaluate and rank supplier offers.
    return evaluate_supplier_offers(
        request=sourcing_request,
        parsed_result=supplier_data,
    )
