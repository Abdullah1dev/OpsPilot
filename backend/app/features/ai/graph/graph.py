
from langgraph.graph import StateGraph, START, END

from app.features.ai.context import AIToolContext
from app.features.ai.state import OpsPilotState

from app.features.ai.supervisor.node import create_supervisor_node
from app.features.ai.supervisor.router import route_to_specialist
from app.features.ai.graph.nodes import create_specialist_nodes


def create_opspilot_graph(context: AIToolContext):

    builder = StateGraph(OpsPilotState)

    supervisor_node = create_supervisor_node()
    specialist_nodes = create_specialist_nodes(context)

    builder.add_node("supervisor", supervisor_node)

    for name, node in specialist_nodes.items():
        builder.add_node(name, node)

    def unsupported_node(state: OpsPilotState) -> dict:
        return {
            "final_response": (
                "I'm sorry, but I cannot handle this request. "
                "I can help with product information, current inventory, "
                "and historical inventory movements."
            ),
            "error": None,
        }

    builder.add_node("unsupported", unsupported_node)

    builder.add_edge(START, "supervisor")

    builder.add_conditional_edges(
        "supervisor",
        route_to_specialist,
        {
            "product": "product",
            "inventory": "inventory",
            "movement": "movement",
            "supplier_intelligence": "supplier_intelligence",
            "unsupported": "unsupported",
            "supervisor_error": END,
        },
    )

    for name in specialist_nodes:
        builder.add_edge(name, END)

    builder.add_edge("unsupported", END)

    return builder.compile()
