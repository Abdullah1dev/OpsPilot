import logging

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.features.ai.context import AIToolContext
from app.features.ai.graph.graph import create_opspilot_graph
from app.features.ai.schemas import (
    AIQueryRequest,
    AIResponse,
    SpecialistType,
)
from app.features.auth.models import User
from app.infrastructure.database.session import get_db
from app.shared.security.authorization import require_permission
from app.shared.security.permissions import Permission


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/ai",
    tags=["AI"],
)


@router.post(
    "/query",
    response_model=AIResponse,
    summary="Ask OpsPilot an operational question",
)
async def ask_ai(
    request: AIQueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission(Permission.ASK_INVENTORY_QUESTIONS)
    ),
) -> AIResponse:

    context = AIToolContext(
        db=db,
        current_user=current_user,
    )

    graph = create_opspilot_graph(context)

    initial_state = {
        "user_query": request.query,
        "user_id": current_user.id,
        "specialist": None,
        "tool_result": None,
        "error": None,
        "final_response": None,
    }

    try:
        result = await graph.ainvoke(initial_state)

        specialist = result.get("specialist")

        return AIResponse(
            response=result["final_response"],
            specialist=specialist or SpecialistType.UNSUPPORTED,
            success=result.get("error") is None,
        )

    except Exception:
        logger.exception("OpsPilot AI request failed.")

        return AIResponse(
            response=(
                "I'm sorry, but I couldn't process your request "
                "right now. Please try again."
            ),
            specialist=SpecialistType.UNSUPPORTED,
            success=False,
        )
