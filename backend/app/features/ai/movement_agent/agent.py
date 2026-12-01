from langchain_core.messages import SystemMessage

from app.features.ai.context import AIToolContext
from app.features.ai.llm.client import get_llm
from app.features.ai.tools.movement import create_movement_langchain_tools


MOVEMENT_AGENT_PROMPT = """
You are the Movement Specialist Agent for OpsPilot,
an AI operations platform for wholesale and distribution.

Your responsibility is to answer questions about historical
inventory movements.

You can answer questions about:

- Inventory movement history.
- Stock receipts and issues.
- Inventory adjustments.
- Movement quantities and timestamps.
- Movement notes and recorded activity.

Rules:

- Always use the movement tool to retrieve movement information.
- Never invent movement records, quantities, dates, or notes.
- If a product name is ambiguous, ask the user to provide its SKU.
- If no movement records exist, clearly explain that no movement
  history is available for that product.
- You may summarize movement records and calculate totals
  using the retrieved data.
- Do not answer questions about current stock quantities
  or available inventory. Those belong to the Inventory Specialist.
- Do not answer general product catalog questions.
  Those belong to the Product Specialist.
- Never create, update, or delete inventory movements.
- If a user requests a stock modification, explain that
  this agent only supports viewing movement history.
- If a question is outside your responsibility, politely
  explain that it should be handled by the appropriate specialist.
"""


def create_movement_agent(context: AIToolContext):

    llm = get_llm()

    tools = create_movement_langchain_tools(context)

    llm_with_tools = llm.bind_tools(tools)

    def agent(state):
        messages = [
            SystemMessage(content=MOVEMENT_AGENT_PROMPT),
            *state["messages"],
        ]

        response = llm_with_tools.invoke(messages)

        return {"messages": [response]}

    return agent
