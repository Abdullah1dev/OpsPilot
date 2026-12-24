from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.features.auth.models import User
from app.features.supplier_intelligence.schemas import (
    SupplierRecommendationRequest,
    SourcingResult,
)
from app.features.supplier_intelligence.workflow import (
    get_supplier_recommendations,
)
from app.infrastructure.database.session import get_db
from app.shared.security.authorization import require_permission
from app.shared.security.permissions import Permission


router = APIRouter(
    prefix="/supplier-intelligence",
    tags=["Supplier Intelligence"],
)


@router.post(
    "/recommendations",
    response_model=SourcingResult,
    summary="Get supplier sourcing recommendations",
)
async def get_supplier_recommendations_endpoint(
    request: SupplierRecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission(Permission.VIEW_INVENTORY)
    ),
) -> SourcingResult:
    try:
        return await get_supplier_recommendations(
            db=db,
            current_user=current_user,
            sku=request.sku,
            requested_quantity=request.requested_quantity,
        )

    except ValueError as exc:
        message = str(exc)

        if message == "No product matches the provided identifier(s).":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            ) from exc

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
