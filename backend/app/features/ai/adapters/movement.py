from app.features.ai.context import AIToolContext
from app.features.ai.schemas import (
    ToolError,
    ToolErrorType,
    ToolResult,
)

from app.features.products.service import (
    get_products,
    get_product_by_sku,
)

from app.features.inventory.service import get_inventory_movements
from app.features.inventory.schemas import InventoryMovementResponse


def get_inventory_movements_tool(
    context: AIToolContext,
    product_name: str | None = None,
    sku: str | None = None,
) -> ToolResult:

    try:
        product_name = product_name.strip() if product_name else None
        sku = sku.strip() if sku else None

        if not product_name and not sku:
            return ToolResult(
                success=False,
                error=ToolError(
                    type=ToolErrorType.VALIDATION_ERROR,
                    message="Provide a product name or SKU.",
                ),
            )

        if product_name == "" or sku == "":
            return ToolResult(
                success=False,
                error=ToolError(
                    type=ToolErrorType.VALIDATION_ERROR,
                    message="Product name and SKU cannot be empty.",
                ),
            )

        # Resolve product using SKU.
        if sku:
            product = get_product_by_sku(
                db=context.db,
                sku=sku,
                current_user=context.current_user,
            )

            if product is None:
                return ToolResult(
                    success=False,
                    error=ToolError(
                        type=ToolErrorType.PRODUCT_NOT_FOUND,
                        message="No product matches the provided SKU.",
                    ),
                )

            # If both identifiers are provided, verify they match.
            if (
                product_name
                and product.name.casefold() != product_name.casefold()
            ):
                return ToolResult(
                    success=False,
                    error=ToolError(
                        type=ToolErrorType.PRODUCT_NOT_FOUND,
                        message="The provided product name and SKU do not match.",
                    ),
                )

        # Resolve product using exact name.
        else:
            products = get_products(
                db=context.db,
                current_user=context.current_user,
                name=product_name,
            )

            exact_matches = [
                item for item in products
                if item.name.casefold() == product_name.casefold()
            ]

            if not exact_matches:
                return ToolResult(
                    success=False,
                    error=ToolError(
                        type=ToolErrorType.PRODUCT_NOT_FOUND,
                        message="No product matches the provided name.",
                    ),
                )

            if len(exact_matches) > 1:
                return ToolResult(
                    success=False,
                    error=ToolError(
                        type=ToolErrorType.AMBIGUOUS_PRODUCT,
                        message=(
                            "Multiple products have this name. "
                            "Please provide a SKU."
                        ),
                    ),
                )

            product = exact_matches[0]

        # Retrieve movement history.
        movements = get_inventory_movements(
            db=context.db,
            product_id=product.id,
            current_user=context.current_user,
        )

        movement_data = [
            InventoryMovementResponse.model_validate(movement).model_dump(
                mode="json"
            )
            for movement in movements
        ]

        return ToolResult(
            success=True,
            data={
                "product_id": product.id,
                "product_name": product.name,
                "sku": product.sku,
                "movements": movement_data,
            },
        )

    except PermissionError:
        return ToolResult(
            success=False,
            error=ToolError(
                type=ToolErrorType.PERMISSION_DENIED,
                message="You do not have permission to view this information.",
            ),
        )

    except ValueError as exc:
        return ToolResult(
            success=False,
            error=ToolError(
                type=ToolErrorType.PRODUCT_NOT_FOUND,
                message=str(exc),
            ),
        )

    except Exception:
        return ToolResult(
            success=False,
            error=ToolError(
                type=ToolErrorType.TOOL_ERROR,
                message="An unexpected error occurred while retrieving movement history.",
            ),
        )
