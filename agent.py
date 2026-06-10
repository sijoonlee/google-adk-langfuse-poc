"""A minimal Google ADK agent with two toy tools.

The tools are intentionally simple and synchronous so that, when traced, each
one shows up as its own tool span under the agent's LLM spans in Langfuse.
"""

import os

from google.adk.agents import Agent

FAKE_WEATHER = {
    "toronto": "12°C, light rain",
    "vancouver": "15°C, cloudy",
    "seoul": "22°C, sunny",
}


def get_weather(city: str) -> dict:
    """Return the current weather for a city.

    Args:
        city: Name of the city to look up (case-insensitive).

    Returns:
        A dict with the lookup status and a human-readable report.
    """
    report = FAKE_WEATHER.get(city.strip().lower())
    if report is None:
        return {"status": "not_found", "city": city}
    return {"status": "ok", "city": city, "report": report}


def calculator(expression: str) -> dict:
    """Evaluate a basic arithmetic expression (e.g. "12 * (3 + 4)").

    Only digits, whitespace, and the operators + - * / ( ) . are allowed.

    Args:
        expression: The arithmetic expression to evaluate.

    Returns:
        A dict with the result or an error message.
    """
    allowed = set("0123456789+-*/(). ")
    if not expression or not set(expression) <= allowed:
        return {"status": "error", "message": "unsupported characters in expression"}
    try:
        result = eval(expression, {"__builtins__": {}}, {})  # noqa: S307 - input is whitelisted above
    except Exception as error:  # noqa: BLE001 - surface any eval failure to the model
        return {"status": "error", "message": str(error)}
    return {"status": "ok", "expression": expression, "result": result}


root_agent = Agent(
    name="poc_assistant",
    model=os.environ.get("AGENT_MODEL", "gemini-2.5-flash"),
    description="A small assistant that can check the weather and do arithmetic.",
    instruction=(
        "You are a concise assistant. Use the get_weather tool for weather "
        "questions and the calculator tool for arithmetic. Answer in one or two "
        "short sentences."
    ),
    tools=[get_weather, calculator],
)
