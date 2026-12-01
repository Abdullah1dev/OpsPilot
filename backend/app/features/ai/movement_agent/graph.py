from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition

from app.features.ai.context import AIToolContext
from app.features.ai.movement_agent.state import MovementAgentState
from app.features.ai.movement_agent.agent import create_movement_agent
from app.features.ai.movement_agent.tool_node import create_movement_tool_node


def create_movement_graph(context: AIToolContext):

    agent = create_movement_agent(context)
    tool_node = create_movement_tool_node(context)

    builder = StateGraph(MovementAgentState)

    builder.add_node("agent", agent)
    builder.add_node("tools", tool_node)

    builder.add_edge(START, "agent")

    builder.add_conditional_edges(
        "agent",
        tools_condition,
    )

    builder.add_edge("tools", "agent")

    return builder.compile()
