from unittest.mock import Mock

from app.features.ai.context import AIToolContext
from app.features.ai.graph.nodes import create_specialist_nodes
from app.features.ai.graph.nodes import (
    create_specialist_nodes,
    run_specialist,
)

def test_specialist_handles_execution_failure(monkeypatch):

    failing_graph = Mock()
    failing_graph.invoke.side_effect = RuntimeError("Simulated failure")

    monkeypatch.setattr(
        "app.features.ai.graph.nodes.create_product_graph",
        lambda context: failing_graph,
    )

    monkeypatch.setattr(
        "app.features.ai.graph.nodes.create_inventory_graph",
        lambda context: failing_graph,
    )

    monkeypatch.setattr(
        "app.features.ai.graph.nodes.create_movement_graph",
        lambda context: failing_graph,
    )

    context = Mock(spec=AIToolContext)

    nodes = create_specialist_nodes(context)

    state = {
        "user_query": "Show Samsung movement history",
        "user_id": 3,
        "specialist": None,
        "tool_result": None,
        "error": None,
        "final_response": None,
    }

    result = nodes["movement"](state)

    assert result["final_response"] is not None
    assert "couldn't complete your request" in result["final_response"]
    assert result["error"]["type"] == "specialist_execution_error"
    
    



def test_specialist_handles_success():
    from langchain_core.messages import AIMessage

    successful_graph = Mock()

    successful_graph.invoke.return_value = {
        "messages": [
            AIMessage(content="Samsung has 20 units in stock.")
        ]
    }

    result = run_specialist(
        successful_graph,
        {
            "user_query": "How many Samsung units do we have?",
            "user_id": 3,
            "specialist": None,
            "tool_result": None,
            "error": None,
            "final_response": None,
        },
    )

    assert result["final_response"] == "Samsung has 20 units in stock."
    assert result["error"] is None