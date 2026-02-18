import os
import json
import asyncio
import nest_asyncio
from textwrap import dedent
from dotenv import load_dotenv
from agno.agent import Agent
from agno.tools.mcp import MCPTools
from agno.models.google import Gemini
from agno.playground import Playground, serve_playground_app
from agno.memory.v2 import Memory  # ✅ pure in-memory

nest_asyncio.apply()
load_dotenv()


# -------------------------------
# Load MCP server config
# -------------------------------
def load_server_params():
    with open("config.json", "r") as f:
        config = json.load(f)
    return config["mcpServers"]["orchestrator-assistant"]

# -------------------------------
# Create FastAPI Playground app
# -------------------------------
async def create_app():
    try:
        server_conf = load_server_params()
        url = server_conf["host"]

        mcp_tools = await MCPTools(
            transport=server_conf["transport"],
            url=url,
            timeout_seconds=60
        ).__aenter__()

        llm = Gemini(api_key=os.getenv("GEMINI_API_KEY"))

        # -------------------------------
        # Pure in-memory session memory
        # -------------------------------
        memory = Memory(model=llm)  # stores memory in Python objects

        # -------------------------------
        # Orchestrator agent
        # -------------------------------
        agent = Agent(
            name="Orchestrator Assistant",
            tools=[mcp_tools],
            model=llm,
            memory=memory,
            instructions=dedent("""
                You are an assistant for CNC, Six Sigma, and Web Scraper queries.
                Always use the MCP tools to answer user questions.
                Provide structured, clear, and complete answers.
            """),
            markdown=True,
            add_history_to_messages=True,
            show_tool_calls=True
        )

        # -------------------------------
        # Dynamic Prefilter agent (CNC Cycle Time)
        # -------------------------------
        cycletime_agent = Agent(
            name="Dynamic Prefilter CNC Agent",
            tools=[mcp_tools],
            model=llm,
            memory=memory,
            instructions=dedent("""
                You are a CNC data analyst.
                Only use the tool `cycletime_agent`.
                Do not call CNC, Six Sigma, or Web scraper tools.
            """),
            markdown=True,
            add_history_to_messages=True,
            show_tool_calls=True
        )

        # -------------------------------
        # OEE Agent
        # -------------------------------
        oee_agent = Agent(
            name="OEE Agent",
            tools=[mcp_tools],
            model=llm,
            memory=memory,
            instructions=dedent("""
                You are an OEE (Overall Equipment Effectiveness) specialist.
                Only use the tool `oee_agent`.
                Do not call CNC, Six Sigma, or Web scraper tools.
            """),
            markdown=True,
            add_history_to_messages=True,
            show_tool_calls=True
        )

        # -------------------------------
        # Playground app
        # -------------------------------
        playground = Playground(
            agents=[agent, cycletime_agent, oee_agent],
            name="CNC/SixSigma/Web Playground",
            description="Agno Playground Demo with FastMCP Tools",
            app_id="fastmcp-demo"
        )
        return playground.get_app()

    except Exception as e:
        print(f"❌ Error creating app: {e}")
        raise

# -------------------------------
# Initialize FastAPI app
# -------------------------------
def initialize_app():
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            nest_asyncio.apply()
            app = loop.run_until_complete(create_app())
        else:
            app = loop.run_until_complete(create_app())
        print("✅ FastAPI application initialized successfully")
        return app
    except Exception as e:
        print(f"❌ Error initializing app: {e}")
        raise

app = initialize_app()

if __name__ == "__main__":
    serve_playground_app("client:app", reload=True)
