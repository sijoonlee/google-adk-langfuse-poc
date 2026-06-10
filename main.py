"""Run the ADK agent against a few prompts and export traces to Langfuse.

Usage:
    uv run main.py                     # runs the built-in demo prompts
    uv run main.py "what's 18 * 7?"    # runs a single prompt you pass in
"""

import asyncio
import sys

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types
from langfuse import Langfuse, propagate_attributes

from agent import root_agent
from telemetry import setup_telemetry

APP_NAME = "google-adk-langfuse-poc"
# ADK's runner user_id. The OpenInference instrumentor reports this as the
# Langfuse trace's user, so set it to the identity you want in the Users
# dashboard.
USER_ID = "credit-card-agent"

DEMO_PROMPTS = [
    "What's the weather in Seoul?",
    "What is 12 * (3 + 4)?",
]


async def ask(
    langfuse: Langfuse, runner: InMemoryRunner, session_id: str, prompt: str
) -> None:
    print(f"\n>>> {prompt}")
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    # propagate_attributes sets trace-level session/tags on every span in the
    # block (including the auto-instrumented ADK spans). user_id comes from ADK.
    with propagate_attributes(session_id=session_id, tags=["google-adk"]):
        # A Langfuse root span becomes the trace's root, so the ADK spans nest
        # under it. set_trace_io gives the trace a human-readable input/output
        # (the prompt and answer) instead of ADK's raw runner-call arguments.
        with langfuse.start_as_current_observation(
            name="credit-card-agent", as_type="span", input=prompt
        ) as span:
            answer = ""
            async for event in runner.run_async(
                user_id=USER_ID, session_id=session_id, new_message=message
            ):
                if event.is_final_response() and event.content:
                    answer = "".join(p.text or "" for p in event.content.parts).strip()
                    print(f"<<< {answer}")
            span.update(output=answer)
            span.set_trace_io(input=prompt, output=answer)


async def main() -> None:
    # override=True so the .env file wins over any stale LANGFUSE_* variables
    # already exported in the shell environment.
    load_dotenv(override=True)
    langfuse = setup_telemetry()

    runner = InMemoryRunner(agent=root_agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID
    )

    prompts = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else DEMO_PROMPTS
    try:
        for prompt in prompts:
            await ask(langfuse, runner, session.id, prompt)
    finally:
        # Flush buffered spans before the process exits so nothing is lost.
        langfuse.flush()
        print("\nTraces flushed to Langfuse. Check your project's Traces view.")


if __name__ == "__main__":
    asyncio.run(main())
