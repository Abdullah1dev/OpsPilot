from langchain_core.messages import HumanMessage, AIMessage

from app.features.ai.context import AIToolContext
from app.features.ai.state import OpsPilotState

from app.features.ai.product_agent.graph import create_product_graph
from app.features.ai.inventory_agent.graph import create_inventory_graph
from app.features.ai.movement_agent.graph import create_movement_graph
from app.features.ai.supplier_intelligence_node import (
    create_supplier_intelligence_node,
)

import logging

logger = logging.getLogger(__name__)

def run_specialist(graph, state: OpsPilotState) -> dict:
    try:
        result = graph.invoke(
            {
                "messages": [
                    HumanMessage(content=state["user_query"])
                ]
            }
        )

        messages = result.get("messages", [])

        for message in reversed(messages):
            if isinstance(message, AIMessage) and not message.tool_calls:
                return {
                    "final_response": message.content,
                    "error": None,
                }

        raise RuntimeError(
            "Specialist did not produce a final response."
        )

    except Exception:
        logger.exception("Specialist execution failed.")

        return {
            "final_response": (
                "I'm sorry, but I couldn't complete your request "
                "due to an internal error. Please try again."
            ),
            "error": {
                "type": "specialist_execution_error",
                "message": "The selected specialist could not complete the request.",
            },
        }



def create_specialist_nodes(context: AIToolContext):

    product_graph = create_product_graph(context)
    inventory_graph = create_inventory_graph(context)
    movement_graph = create_movement_graph(context)
    supplier_intelligence_node = create_supplier_intelligence_node(context)

    return {
        "product": lambda state: run_specialist(product_graph, state),
        "inventory": lambda state: run_specialist(inventory_graph, state),
        "movement": lambda state: run_specialist(movement_graph, state),
         "supplier_intelligence": supplier_intelligence_node,
    }
    


