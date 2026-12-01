from langgraph.prebuilt import ToolNode

from app.features.ai.context import AIToolContext
from app.features.ai.tools.movement import create_movement_langchain_tools


def create_movement_tool_node(context: AIToolContext):

    tools = create_movement_langchain_tools(context)

    return ToolNode(tools)
