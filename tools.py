import requests
import json
import math
from ddgs import DDGS


def get_weather(city: str) -> str:
    """
    Fetches live weather for any city.
    Uses wttr.in API - completely FREE, no API key needed!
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


def calculate(expression: str) -> str:
    """
    Evaluates a math expression.
    Supports simple and complex expressions like '50000 * (1.08 ** 10)'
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


def compound_interest(principal: float, rate: float, years: int) -> str:
    """
    Calculates compound interest for FD or any investment.
    Formula: A = P * (1 + r/100)^t

    principal = initial investment amount (e.g. 50000)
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


def web_search(query: str, max_results: int = 3) -> str:
    """
    Performs a real-time web search using DuckDuckGo.
    Completely FREE, no API key needed!

    query       = search query (e.g. "India GDP 2026")
    max_results = number of results to return (default 3)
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


def get_random_fact() -> str:
    """
    Returns an interesting random fact.
    Uses uselessfacts.jsph.pl API - completely FREE!
    """
    try:
        url = "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en"
        response = requests.get(url, timeout=10)
        data = response.json()
        return f"Interesting Fact: {data['text']}"
    except Exception as e:
        return f"Could not fetch fact. Error: {e}"
