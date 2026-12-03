
from unittest.mock import Mock

from app.features.ai.context import AIToolContext
from app.features.ai.graph.graph import create_opspilot_graph


def test_opspilot_graph_handles_supervisor_failure(monkeypatch):
    # Simulate an LLM failure.
    mock_supervisor = Mock()
    mock_supervisor.invoke.side_effect = RuntimeError(
        "Simulated OpenRouter failure"
    )

    monkeypatch.setattr(
        "app.features.ai.supervisor.node.create_supervisor_agent",
        lambda: mock_supervisor,
    )

    # Track whether any specialist gets executed.
    specialist_calls = []

    def create_fake_specialist(name):
        def specialist_node(state):
            specialist_calls.append(name)
            return {}
        return specialist_node

    monkeypatch.setattr(
        "app.features.ai.graph.graph.create_specialist_nodes",
        lambda context: {
            "product": create_fake_specialist("product"),
            "inventory": create_fake_specialist("inventory"),
            "movement": create_fake_specialist("movement"),
        },
    )

    graph = create_opspilot_graph(Mock(spec=AIToolContext))

    result = graph.invoke({
        "user_query": "Find Samsung",
        "user_id": 3,
        "specialist": None,
        "tool_result": None,
        "error": None,
        "final_response": None,
    })

    # Verify safe failure handling.
    assert result["specialist"] is None
    assert result["error"]["type"] == "supervisor_execution_error"
    assert "couldn't process your request" in result["final_response"]

    # Verify that no specialist was executed.
    assert specialist_calls == []
