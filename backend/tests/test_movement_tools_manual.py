from app.features.auth.models import User
from app.infrastructure.database.session import SessionLocal
from app.features.ai.context import AIToolContext
from app.features.ai.tools.movement import create_movement_langchain_tools


def test_movement_tool():

    db = SessionLocal()

    try:
        current_user = db.query(User).filter(User.id == 3).first()

        if current_user is None:
            raise ValueError("ADMIN test user not found.")

        context = AIToolContext(
            db=db,
            current_user=current_user,
        )

        tools = create_movement_langchain_tools(context)

        # Inspect tool definitions.
        for movement_tool in tools:
            print("\nTool name:", movement_tool.name)
            print("Description:", movement_tool.description)
            print("Arguments:", movement_tool.args)

        # Execute the actual LangChain tool.
        movement_tool = tools[0]

        result = movement_tool.invoke({
            "product_name": "Samsung",
            "sku": None,
        })

        print("\nTool execution result:")
        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    test_movement_tool()
