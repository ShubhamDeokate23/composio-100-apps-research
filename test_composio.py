import os
from dotenv import load_dotenv
from composio import Composio

load_dotenv()
key = os.getenv("COMPOSIO_API_KEY")
print("Key length:", len(key) if key else None)
print("Key preview:", key[:8] + "..." + key[-4:] if key else None)
composio = Composio(api_key=os.getenv("COMPOSIO_API_KEY"))

# Create a session for a "user" - required by the new SDK even for solo scripts
session = composio.create(user_id="shubham_research_agent")

# Get available tools for this session (defaults to broad meta-tools)
tools = session.tools()
print(f"Connected. Session created, {len(tools)} tools available.")