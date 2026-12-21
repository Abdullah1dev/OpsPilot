import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from sqlalchemy.orm import Session

from app.features.google_integration.token_service import (
    get_valid_google_access_token,
)

ALLOWED_GOOGLE_SHEETS_TOOLS = {
    "get_spreadsheet",
    "get_values",
}



GOOGLE_SHEETS_MCP_ENDPOINT = (
    "https://sheetsmcp.googleapis.com/mcp/v1"
)




async def list_google_sheets_mcp_tools(
    db: Session,
):
    # Step 1: Obtain a valid Google access token.
    access_token = await get_valid_google_access_token(db)

    # Step 2: Configure the HTTP client with Google authentication.
    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {access_token}",
        },
        timeout=httpx2.Timeout(
            30.0,
            read=300.0,
        ),
    ) as http_client:

        # Step 3: Establish the MCP Streamable HTTP transport.
        transport = streamable_http_client(
            GOOGLE_SHEETS_MCP_ENDPOINT,
            http_client=http_client,
        )

        # Step 4: Open the MCP client session.
        async with Client(transport) as client:

            # Step 5: Discover the tools provided by Google.
            tools_result = await client.list_tools()

            return tools_result
        

#Actually calls MCP tools
async def call_google_sheets_mcp_tool(
    db: Session,
    tool_name: str,
    arguments: dict,
):
    # Only allow approved read-only tools.
    if tool_name not in ALLOWED_GOOGLE_SHEETS_TOOLS:
        raise ValueError(
            "This Google Sheets MCP tool is not allowed."
        )

    # Get a valid access token.
    access_token = await get_valid_google_access_token(db)

    # Create an authenticated HTTP client.
    async with httpx2.AsyncClient(
        headers={
            "Authorization": f"Bearer {access_token}"
        },
        timeout=httpx2.Timeout(30.0, read=300.0),
    ) as http_client:

        # Establish the MCP connection.
        transport = streamable_http_client(
            GOOGLE_SHEETS_MCP_ENDPOINT,
            http_client=http_client,
        )

        async with Client(transport) as client:

            # Execute the requested MCP tool.
            result = await client.call_tool(
                tool_name,
                arguments,
            )

            return result
