from langchain_core.messages import HumanMessage, AIMessage

from app.features.ai.context import AIToolContext
from app.features.ai.state import OpsPilotState

from app.features.ai.product_agent.graph import create_product_graph
from app.features.ai.inventory_agent.graph import create_inventory_graph
from app.features.ai.movement_agent.graph import create_movement_graph


def create_specialist_nodes(context: AIToolContext):

    product_graph = create_product_graph(context)
    inventory_graph = create_inventory_graph(context)
    movement_graph = create_movement_graph(context)

    def run_specialist(graph, state: OpsPilotState) -> dict:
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
                    "final_response": message.content
                }

        raise RuntimeError(
            "Specialist did not produce a final response."
        )

    def product_node(state: OpsPilotState) -> dict:
        return run_specialist(product_graph, state)

    def inventory_node(state: OpsPilotState) -> dict:
        return run_specialist(inventory_graph, state)

    def movement_node(state: OpsPilotState) -> dict:
        return run_specialist(movement_graph, state)

    return {
        "product": product_node,
        "inventory": inventory_node,
        "movement": movement_node,
    }
