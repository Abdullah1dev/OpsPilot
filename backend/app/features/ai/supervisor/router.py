
from app.features.ai.state import OpsPilotState
from app.features.ai.schemas import SpecialistType


def route_to_specialist(state: OpsPilotState) -> str:
    # A Supervisor failure must not be treated as an unsupported query.
    if state.get("error") is not None:
        return "supervisor_error"

    specialist = state["specialist"]

    if specialist == SpecialistType.PRODUCT:
        return "product"

    if specialist == SpecialistType.INVENTORY:
        return "inventory"

    if specialist == SpecialistType.MOVEMENT:
        return "movement"
    
    if specialist == SpecialistType.SUPPLIER_INTELLIGENCE:
        return "supplier_intelligence"
    

    if specialist == SpecialistType.UNSUPPORTED:
        return "unsupported"

    raise ValueError(f"Invalid specialist decision: {specialist}")
