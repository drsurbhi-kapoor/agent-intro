"""
MCP Server - Exposes agent tools via the Model Context Protocol.

Any MCP-compatible client (Cursor IDE, Claude Desktop, etc.)
can connect to this server and use the tools defined here.
"""

import math
import requests
from ddgs import DDGS
from mcp.server.fastmcp import FastMCP

# Create the MCP server and give it a name
# This name appears in Cursor IDE's MCP settings
mcp = FastMCP("My Agent Tools")


# ─────────────────────────────────────────────────────────────
# @mcp.tool() decorator marks a function as an MCP tool,
# making it accessible to any connected MCP client.
# ─────────────────────────────────────────────────────────────

@mcp.tool()
def get_weather(city: str) -> str:
    """
    Fetch live current weather for any city.
    Examples: Delhi, Mumbai, London, New York
    """
    try:
        url = f"https://wttr.in/{city}?format=j1"
        response = requests.get(url, timeout=10)
        data = response.json()

        current  = data['current_condition'][0]
        temp     = current['temp_C']
        feels    = current['FeelsLikeC']
        humidity = current['humidity']
        desc     = current['weatherDesc'][0]['value']

        return (
            f"Weather in {city}: {temp}°C | "
            f"Feels like {feels}°C | "
            f"Humidity {humidity}% | "
            f"{desc}"
        )
    except Exception as e:
        return f"Could not fetch weather for '{city}'. Error: {e}"


@mcp.tool()
def calculate(expression: str) -> str:
    """
    Evaluate a math expression.
    Examples: '2+2', '10*5', '50000 * (1.08 ** 10)'
    """
    try:
        allowed = {
            "__builtins__": {},
            "math": math,
            "sqrt": math.sqrt,
            "pow": math.pow,
            "round": round,
            "abs": abs,
        }
        result = eval(expression, allowed)
        if isinstance(result, float):
            result = round(result, 2)
        return f"{expression} = {result}"
    except Exception as e:
        return f"Calculation failed. Error: {e}"


@mcp.tool()
def compound_interest(principal: float, rate: float, years: int) -> str:
    """
    Calculate compound interest for FD or any investment.
    principal = initial amount (e.g. 50000)
    rate      = yearly interest rate in % (e.g. 8)
    years     = investment duration in years (e.g. 10)
    """
    try:
        amount   = principal * (1 + rate / 100) ** years
        interest = amount - principal
        return (
            f"FD Calculation:\n"
            f"  Principal:  ₹{principal:,.0f}\n"
            f"  Rate:       {rate}% per year\n"
            f"  Duration:   {years} years\n"
            f"  Maturity:   ₹{amount:,.2f}\n"
            f"  Interest:   ₹{interest:,.2f}"
        )
    except Exception as e:
        return f"Calculation failed. Error: {e}"


@mcp.tool()
def web_search(query: str, max_results: int = 3) -> str:
    """
    Perform a real-time internet search using DuckDuckGo.
    Use for latest news, current prices, or recent events.
    Examples: 'gold price India today', 'IPL 2026 winner'
    """
    try:
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(
                    f"Title: {r['title']}\n"
                    f"Link:  {r['href']}\n"
                    f"Info:  {r['body']}\n"
                )
        if not results:
            return "No results found."
        return f"Search results for '{query}':\n\n" + "\n---\n".join(results)
    except Exception as e:
        return f"Search failed. Error: {e}"


@mcp.tool()
def get_random_fact() -> str:
    """
    Returns an interesting random fact.
    Use when asked for a fun or interesting fact.
    """
    try:
        url = "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en"
        response = requests.get(url, timeout=10)
        data = response.json()
        return f"Interesting Fact: {data['text']}"
    except Exception as e:
        return f"Could not fetch fact. Error: {e}"


# ─────────────────────────────────────────────────────────────
# Run the server - required for Cursor and other MCP clients
# to connect via stdio transport
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    mcp.run()
