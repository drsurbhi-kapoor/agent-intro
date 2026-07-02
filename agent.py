from openai import OpenAI
from dotenv import load_dotenv
import os
import json

from tools import get_weather, calculate, compound_interest, get_random_fact, web_search

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

# ─────────────────────────────────────────────────────────────
# CONVERSATION MEMORY
# Stored outside the function so it persists across all questions
# in a single session.
# ─────────────────────────────────────────────────────────────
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

# ─────────────────────────────────────────────────────────────
# TOOLS DEFINITION
# This is the "menu" we send to the LLM so it knows what
# tools are available and when to use them.
# ─────────────────────────────────────────────────────────────
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Fetches live current weather for any city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "City name, e.g. Delhi, Mumbai, London"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": (
                "Evaluates simple or complex math expressions. "
                "Examples: '2+2', '10*5', '50000 * (1.08 ** 10)'. "
                "Use only numbers and operators."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Math expression, e.g. '2+2' or '50000 * (1.08 ** 10)'"
                    }
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "compound_interest",
            "description": (
                "Calculates compound interest for FD or investments. "
                "Use when asked: 'I invest X at Y% for Z years, how much do I get?'"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {
                        "type": "number",
                        "description": "Initial investment amount, e.g. 50000"
                    },
                    "rate": {
                        "type": "number",
                        "description": "Yearly interest rate in percent, e.g. 8"
                    },
                    "years": {
                        "type": "integer",
                        "description": "Investment duration in years, e.g. 10"
                    }
                },
                "required": ["principal", "rate", "years"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_random_fact",
            "description": "Returns an interesting random fact. Use when asked for a fun fact.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Performs a real-time internet search. "
                "Use for latest news, current prices, recent events. "
                "Examples: 'gold price India today', 'IPL 2026 winner', 'petrol rate Delhi'"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query, e.g. 'gold rate India today 2026'"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Number of results to return, default 3"
                    }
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
        return compound_interest(
            tool_args["principal"],
            tool_args["rate"],
            tool_args["years"]
        )
    elif tool_name == "get_random_fact":
        return get_random_fact()
    elif tool_name == "web_search":
        return web_search(
            tool_args["query"],
            tool_args.get("max_results", 3)
        )
    else:
        return f"Unknown tool: {tool_name}"


def run_agent(user_question):
    """
    ReAct Loop - the core brain of the agent.

    ReAct = Reason + Act
    - Reason: LLM decides what to do
    - Act:    Calls a tool
    - Observe: Gets the result
    - Repeat until a final answer is produced
    """
    print(f"\nYou: {user_question}")
    print("=" * 50)

    # Add user question to conversation history
    conversation_history.append({
        "role": "user",
        "content": user_question
    })

    MAX_STEPS = 5   # Safety limit to prevent infinite loops
    step = 1

    # ─── ReAct LOOP ───
    while step <= MAX_STEPS:
        print(f"\n[Step {step}] Thinking...")

        response = client.chat.completions.create(
            model="openrouter/free",
            messages=conversation_history,
            tools=TOOLS,
            tool_choice="auto"
        )

        llm_message = response.choices[0].message

        if llm_message.tool_calls:
            # LLM requested a tool call
            conversation_history.append(llm_message)

            for tool_call in llm_message.tool_calls:
                tool_name = tool_call.function.name
                tool_args = json.loads(tool_call.function.arguments)

                print(f"[Step {step}] Tool: {tool_name}({tool_args})")

                result = run_tool(tool_name, tool_args)
                print(f"[Step {step}] Result: {result}")

                conversation_history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result
                })
        else:
            # Final answer received - save and break the loop
            conversation_history.append({
                "role": "assistant",
                "content": llm_message.content
            })
            print(f"\nAgent: {llm_message.content}")
            break

        step += 1
    else:
        print("\n[!] Maximum steps reached. Please try again.")


# ─── ENTRY POINT ───
if __name__ == "__main__":
    print("╔══════════════════════════════════════╗")
    print("║   AI Agent - 5 Tools Available      ║")
    print("║   Weather | Calc | FD | Facts | Web ║")
    print("║   Type 'exit' to quit                ║")
    print("╚══════════════════════════════════════╝")
    print("\nConversation memory is ON - I remember the full session!")

    while True:
        question = input("\nYour question: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if question:
            run_agent(question)
