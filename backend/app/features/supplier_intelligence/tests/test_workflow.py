from unittest.mock import AsyncMock, patch

import pytest

from app.features.supplier_intelligence.workflow import (
    get_supplier_recommendations,
)
from app.features.supplier_intelligence.schemas import (
    SupplierParseResult,
)


@pytest.mark.asyncio
async def test_sufficient_stock_skips_supplier_lookup():
    with patch(
        "app.features.supplier_intelligence.workflow.get_inventory"
    ) as mock_inventory, patch(
        "app.features.supplier_intelligence.workflow.load_supplier_offers",
        new_callable=AsyncMock,
    ) as mock_supplier_lookup:

        mock_inventory.return_value.quantity_available = 20
        mock_inventory.return_value.sku = "DELL-LAT-5550"

        result = await get_supplier_recommendations(
            db=None,
            current_user=None,
            sku="DELL-LAT-5550",
            requested_quantity=10,
        )

        assert result.shortage_quantity == 0
        assert result.recommendations == []

        mock_supplier_lookup.assert_not_awaited()


@pytest.mark.asyncio
async def test_shortage_triggers_supplier_lookup():
    with patch(
        "app.features.supplier_intelligence.workflow.get_inventory"
    ) as mock_inventory, patch(
        "app.features.supplier_intelligence.workflow.load_supplier_offers",
        new_callable=AsyncMock,
    ) as mock_supplier_lookup, patch(
        "app.features.supplier_intelligence.workflow.evaluate_supplier_offers"
    ) as mock_evaluator:

        mock_inventory.return_value.quantity_available = 5
        mock_inventory.return_value.sku = "DELL-LAT-5550"

        supplier_data = SupplierParseResult()
        mock_supplier_lookup.return_value = supplier_data
        mock_evaluator.return_value = "evaluated"

        result = await get_supplier_recommendations(
            db=None,
            current_user=None,
            sku="DELL-LAT-5550",
            requested_quantity=10,
        )

        assert result == "evaluated"

        mock_supplier_lookup.assert_awaited_once()
        mock_evaluator.assert_called_once()


@pytest.mark.asyncio
async def test_missing_spreadsheet_id_raises_error_when_shortage_exists():
    with patch(
        "app.features.supplier_intelligence.workflow.get_inventory"
    ) as mock_inventory, patch(
        "app.features.supplier_intelligence.workflow.load_supplier_offers",
        new_callable=AsyncMock,
    ) as mock_supplier_lookup, patch(
        "app.features.supplier_intelligence.workflow.settings.google_supplier_spreadsheet_id",
        None,
    ):

        mock_inventory.return_value.quantity_available = 5
        mock_inventory.return_value.sku = "DELL-LAT-5550"

        with pytest.raises(
            RuntimeError,
            match="spreadsheet ID is not configured",
        ):
            await get_supplier_recommendations(
                db=None,
                current_user=None,
                sku="DELL-LAT-5550",
                requested_quantity=10,
            )

        mock_supplier_lookup.assert_not_awaited()


@pytest.mark.asyncio
async def test_inventory_error_prevents_supplier_lookup():
    with patch(
        "app.features.supplier_intelligence.workflow.get_inventory",
        side_effect=ValueError("Inventory not found."),
    ), patch(
        "app.features.supplier_intelligence.workflow.load_supplier_offers",
        new_callable=AsyncMock,
    ) as mock_supplier_lookup:

        with pytest.raises(ValueError, match="Inventory not found"):
            await get_supplier_recommendations(
                db=None,
                current_user=None,
                sku="UNKNOWN-SKU",
                requested_quantity=10,
            )

        mock_supplier_lookup.assert_not_awaited()
