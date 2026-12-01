from app.features.ai.state import OpsPilotState
from app.features.ai.supervisor.agent import create_supervisor_agent


def create_supervisor_node():
    supervisor = create_supervisor_agent()

    def supervisor_node(state: OpsPilotState) -> dict:
        decision = supervisor.invoke(
            {"user_query": state["user_query"]}
        )

        return {
            "specialist": decision.specialist
        }

    return supervisor_node
