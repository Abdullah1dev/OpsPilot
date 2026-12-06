
from app.infrastructure.database.session import SessionLocal
from app.features.auth.models import User

from app.features.ai.context import AIToolContext
from app.features.ai.schemas import SpecialistType
from app.features.ai.graph.graph import create_opspilot_graph


def test_opspilot_end_to_end():

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.id == 3,
            User.is_active == True,
        ).first()

        assert user is not None, "Active test user not found"

        context = AIToolContext(
            db=db,
            current_user=user,
        )

        graph = create_opspilot_graph(context)

        test_cases = [
            {
                "query": "Find Samsung in our product catalog.",
                "expected_specialist": SpecialistType.PRODUCT,
            },
            {
                "query": "How many Samsung units do we currently have?",
                "expected_specialist": SpecialistType.INVENTORY,
            },
            {
                "query": "Show me the movement history for SKU Admin-create1122.",
                "expected_specialist": SpecialistType.MOVEMENT,
            },
            {
                "query": "What is the weather in Islamabad?",
                "expected_specialist": SpecialistType.UNSUPPORTED,
            },
        ]

        for case in test_cases:

            result = graph.invoke({
                "user_query": case["query"],
                "user_id": user.id,
                "specialist": None,
                "tool_result": None,
                "error": None,
                "final_response": None,
            })

            print(f"\nQuery: {case['query']}")
            print(f"Selected specialist: {result['specialist']}")
            print(f"Final response: {result['final_response']}")
            print(f"Error: {result['error']}")

            assert result["specialist"] == case["expected_specialist"]
            assert result["final_response"]
            assert result["error"] is None

    finally:
        db.close()
