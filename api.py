"""
FastAPI Backend - Serves the chat UI and handles agent requests.

Endpoints:
- GET  /       → Serves the HTML chat page
- POST /chat   → Receives user message, returns agent response
- POST /reset  → Clears conversation history
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv
import os
import json

from tools import get_weather, calculate, compound_interest, get_random_fact, web_search

load_dotenv()

app = FastAPI(title="My AI Agent")

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

# Conversation memory - persists until the API server restarts
conversation_history = [
    {
        "role": "system",
        "content": (
            "You are a helpful assistant with access to 5 tools:\n"
            "1. get_weather        - live weather for any city\n"
            "2. calculate          - evaluate math expressions\n"
            "3. compound_interest  - FD / investment calculations\n"
            "4. get_random_fact    - interesting random facts\n"
            "5. web_search         - real-time internet search\n\n"
            "Always use the appropriate tool when answering questions "
            "about current data, calculations, or real-time information. "
            "Never guess - use web_search for anything recent."
        )
    }
]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Fetches live current weather for any city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g. Delhi, Mumbai, London"}
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Evaluates math expressions like '2+2' or '50000 * (1.08 ** 10)'",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {"type": "string", "description": "Math expression to evaluate"}
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compound_interest",
            "description": "Calculates compound interest for FD or investments",
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Initial investment amount"},
                    "rate": {"type": "number", "description": "Yearly interest rate in percent"},
                    "years": {"type": "integer", "description": "Investment duration in years"}
                },
                "required": ["principal", "rate", "years"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_random_fact",
            "description": "Returns an interesting random fact",
            "parameters": {"type": "object", "properties": {}}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Real-time internet search for latest news, prices, or events",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query"},
                    "max_results": {"type": "integer", "description": "Number of results, default 3"}
                },
                "required": ["query"]
            }
        }
    }
]


def run_tool(tool_name, tool_args):
    """Dispatches the correct tool function based on tool name."""
    if tool_name == "get_weather":
        return get_weather(tool_args["city"])
    elif tool_name == "calculate":
        return calculate(tool_args["expression"])
    elif tool_name == "compound_interest":
        return compound_interest(tool_args["principal"], tool_args["rate"], tool_args["years"])
    elif tool_name == "get_random_fact":
        return get_random_fact()
    elif tool_name == "web_search":
        return web_search(tool_args["query"], tool_args.get("max_results", 3))
    return f"Unknown tool: {tool_name}"


# Request schema - tells FastAPI what the /chat endpoint expects
class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
    """
    Main chat endpoint.
    Receives user message → runs agent ReAct loop → returns answer.
    """
    conversation_history.append({
        "role": "user",
        "content": request.message
    })

    tools_used = []
    MAX_STEPS = 5
    step = 1

    # ReAct Loop
    while step <= MAX_STEPS:
        response = client.chat.completions.create(
            model="openrouter/free",
            messages=conversation_history,
            tools=TOOLS,
            tool_choice="auto"
        )

        llm_message = response.choices[0].message

        if llm_message.tool_calls:
            conversation_history.append(llm_message)

            for tool_call in llm_message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)
                result    = run_tool(tool_name, tool_args)

                # Track tool usage to display in the UI
                tools_used.append({
                    "tool":   tool_name,
                    "args":   tool_args,
                    "result": result
                })

                conversation_history.append({
                    "role":         "tool",
                    "tool_call_id": tool_call.id,
                    "content":      result
                })
        else:
            conversation_history.append({
                "role":    "assistant",
                "content": llm_message.content
            })
            return {
                "answer":     llm_message.content,
                "tools_used": tools_used
            }

        step += 1

    return {"answer": "Maximum steps reached. Please try again.", "tools_used": tools_used}


@app.post("/reset")
def reset():
    """Clears conversation history and starts a fresh session."""
    conversation_history.clear()
    conversation_history.append({
        "role": "system",
        "content": (
            "You are a helpful assistant with 5 tools: "
            "get_weather, calculate, compound_interest, get_random_fact, web_search. "
            "Always use the right tool for real-time or calculation questions."
        )
    })
    return {"status": "Conversation reset successfully!"}


@app.get("/")
def root():
    """Serves the HTML chat page."""
    with open("static/index.html", encoding="utf-8") as f:
        return HTMLResponse(f.read())
