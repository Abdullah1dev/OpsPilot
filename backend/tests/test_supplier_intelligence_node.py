import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from app.features.ai.context import AIToolContext
from app.features.ai.supplier_intelligence_node import (
    create_supplier_intelligence_node,
)




def test_supplier_node_handles_missing_product(monkeypatch):

    intent = SimpleNamespace(
        sku=None,
        product_name=None,
        requested_quantity=20,
    )

    extractor = Mock()
    extractor.ainvoke = AsyncMock(return_value=intent)

    llm = Mock()
    llm.with_structured_output.return_value = extractor

    monkeypatch.setattr(
        "app.features.ai.supplier_intelligence_node.get_llm",
        lambda: llm,
    )

    inventory_mock = Mock()
    sourcing_mock = Mock()

    monkeypatch.setattr(
        "app.features.ai.supplier_intelligence_node.get_inventory",
        inventory_mock,
    )

    monkeypatch.setattr(
        "app.features.ai.supplier_intelligence_node.get_supplier_recommendations",
        sourcing_mock,
    )

    context = Mock(spec=AIToolContext)
    node = create_supplier_intelligence_node(context)

    state = {
        "user_query": "I need 20 units. Find the best supplier.",
        "user_id": 3,
        "specialist": None,
        "tool_result": None,
        "error": None,
        "final_response": None,
    }

    result = asyncio.run(node(state))

    assert "Which product do you want to source?" in result["final_response"]
    assert result["error"] is None

    inventory_mock.assert_not_called()
    sourcing_mock.assert_not_called()
