from app.features.ai.state import OpsPilotState
from app.features.ai.schemas import SpecialistType


def route_to_specialist(state: OpsPilotState) -> str:
    specialist = state["specialist"]

    if specialist == SpecialistType.PRODUCT:
        return "product"

    if specialist == SpecialistType.INVENTORY:
        return "inventory"

    if specialist == SpecialistType.MOVEMENT:
        return "movement"

    return "unsupported"
