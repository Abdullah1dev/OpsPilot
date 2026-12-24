import logging

from langchain_core.messages import SystemMessage, HumanMessage

from app.features.ai.context import AIToolContext
from app.features.ai.llm.client import get_llm
from app.features.ai.schemas import SupplierSourcingIntent
from app.features.inventory.service import get_inventory
from app.features.supplier_intelligence.workflow import (
    get_supplier_recommendations,
)
from app.features.ai.state import OpsPilotState


logger = logging.getLogger(__name__)



def create_supplier_intelligence_node(context: AIToolContext):

    async def supplier_intelligence_node(state: OpsPilotState) -> dict:

        try:
            # Step 1: Extract sourcing information.
            extractor = get_llm().with_structured_output(
                SupplierSourcingIntent
            )

            intent = await extractor.ainvoke(
                [
                    SystemMessage(
                        content=(
                            "Extract supplier sourcing information from "
                            "the user's request. Identify the product SKU "
                            "or product name whenever explicitly mentioned. "
                            "Extract the requested quantity if provided. "
                            "Never invent a SKU, product name, or quantity. "
                            "If both SKU and product name are provided, "
                            "extract both. "
                            "If the user mentions a product name without a SKU, "
                            "populate product_name and leave sku as null. "
                            "If no quantity is specified, return null."
                        )
                    ),
                    HumanMessage(content=state["user_query"]),
                ]
            )

            # Step 2: Validate the extracted product identifier.
            if not intent.sku and not intent.product_name:
                return {
                    "final_response": (
                        "Which product do you want to source? "
                        "Please provide its name or SKU."
                    ),
                    "error": None,
                }

            # Step 3: Validate the requested quantity.
            if intent.requested_quantity is None:
                return {
                    "final_response": (
                        "How many units do you need? "
                        "Please specify the requested quantity "
                        "so I can check inventory and supplier availability."
                    ),
                    "error": None,
                }

            # Step 4: Resolve the product using internal inventory.
            inventory = get_inventory(
                db=context.db,
                current_user=context.current_user,
                product_name=intent.product_name,
                sku=intent.sku,
            )

            # Step 5: Run the existing supplier sourcing workflow.
            result = await get_supplier_recommendations(
                db=context.db,
                current_user=context.current_user,
                sku=inventory.sku,
                requested_quantity=intent.requested_quantity,
            )

            # Step 6: Prepare the response.
            if result.shortage_quantity == 0:
                response = (
                    f"Internal inventory has sufficient stock for "
                    f"{result.sku}. Requested quantity: "
                    f"{result.requested_quantity}. Available quantity: "
                    f"{result.internal_available_quantity}. "
                    "No supplier sourcing is required."
                )

            elif not result.recommendations:
                response = (
                    f"Internal stock for {result.sku} is "
                    f"{result.internal_available_quantity} units, "
                    f"but {result.requested_quantity} units were requested. "
                    f"The shortage is {result.shortage_quantity} units. "
                    "No eligible supplier was found."
                )

            else:
                recommendations = []

                for supplier in result.recommendations:
                    recommendations.append(
                        (
                            f"- {supplier.supplier_name} "
                            f"({supplier.supplier_id}): "
                            f"{supplier.available_quantity} units available, "
                            f"unit price {supplier.currency} "
                            f"{supplier.unit_price}, "
                            f"estimated total "
                            f"{supplier.currency} "
                            f"{supplier.estimated_total_cost}."
                        )
                    )

                response = (
                    f"SKU: {result.sku}\n"
                    f"Requested quantity: {result.requested_quantity}\n"
                    f"Internal available stock: "
                    f"{result.internal_available_quantity}\n"
                    f"Shortage: {result.shortage_quantity}\n\n"
                    "Eligible supplier recommendations:\n"
                    + "\n".join(recommendations)
                    + "\n\nThese are recommendations only. "
                    "No purchase order or inventory change was made."
                )

            return {
                "final_response": response,
                "error": None,
            }

        except ValueError as exc:
            return {
                "final_response": str(exc),
                "error": None,
            }

        except Exception:
            logger.exception(
                "Supplier intelligence specialist failed."
            )

            return {
                "final_response": (
                    "I couldn't complete the supplier sourcing request. "
                    "Please check the product details and try again."
                ),
                "error": {
                    "type": "supplier_intelligence_error",
                    "message": (
                        "The supplier intelligence specialist "
                        "could not complete the request."
                    ),
                },
            }

    return supplier_intelligence_node
