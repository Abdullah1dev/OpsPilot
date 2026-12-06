from unittest.mock import Mock

from app.features.ai.schemas import SpecialistType
from app.features.ai.supervisor.node import create_supervisor_node


def test_supervisor_handles_success(monkeypatch):
    mock_supervisor = Mock()
    mock_supervisor.invoke.return_value = Mock(
        specialist=SpecialistType.PRODUCT
    )

    monkeypatch.setattr(
        "app.features.ai.supervisor.node.create_supervisor_agent",
        lambda: mock_supervisor,
    )

    node = create_supervisor_node()

    result = node({"user_query": "Find Samsung"})

    assert result["specialist"] == SpecialistType.PRODUCT
    assert result["error"] is None


def test_supervisor_handles_execution_failure(monkeypatch):
    mock_supervisor = Mock()
    mock_supervisor.invoke.side_effect = RuntimeError(
        "Simulated LLM failure"
    )

    monkeypatch.setattr(
        "app.features.ai.supervisor.node.create_supervisor_agent",
        lambda: mock_supervisor,
    )

    node = create_supervisor_node()

    result = node({"user_query": "Find Samsung"})

    assert result["specialist"] is None
    assert result["error"]["type"] == "supervisor_execution_error"
    assert result["final_response"] is not None
    assert "couldn't process your request" in result["final_response"]
