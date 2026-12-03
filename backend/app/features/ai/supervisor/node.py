
import logging

from app.features.ai.state import OpsPilotState
from app.features.ai.supervisor.agent import create_supervisor_agent


logger = logging.getLogger(__name__)


def create_supervisor_node():
    supervisor = create_supervisor_agent()

    def supervisor_node(state: OpsPilotState) -> dict:
        try:
            decision = supervisor.invoke(
                {"user_query": state["user_query"]}
            )

            return {
                "specialist": decision.specialist,
                "error": None,
            }

        except Exception:
            logger.exception("Supervisor execution failed.")

            return {
                "specialist": None,
                "final_response": (
                    "I'm sorry, but I couldn't process your request "
                    "right now. Please try again."
                ),
                "error": {
                    "type": "supervisor_execution_error",
                    "message": "The supervisor could not determine the appropriate specialist.",
                },
            }

    return supervisor_node
