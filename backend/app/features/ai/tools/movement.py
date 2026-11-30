from langchain_core.tools import tool

from app.features.ai.context import AIToolContext
from app.features.ai.adapters.movement import (
    get_inventory_movements_tool,
)


def create_movement_langchain_tools(context: AIToolContext):

    @tool
    def get_inventory_movements(
        product_name: str | None = None,
        sku: str | None = None,
    ) -> dict:
        """
        Retrieve historical inventory movements for a product.

        Use this tool when users ask about:
        - Inventory movement history
        - Stock receipts
        - Stock issues
        - Stock adjustments
        - When stock movements occurred

        Identify products using their exact name or SKU.
        If a product name is ambiguous, ask the user for its SKU.

        Do not use this tool for current stock quantities,
        product catalog searches, or recording new movements.
        """

        result = get_inventory_movements_tool(
            context=context,
            product_name=product_name,
            sku=sku,
        )

        return result.model_dump()

    return [get_inventory_movements]
