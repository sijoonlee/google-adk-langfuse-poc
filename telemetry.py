"""Wire Google ADK traces to Langfuse using the official integration.

Follows https://langfuse.com/integrations/frameworks/google-adk: the Langfuse
client configures the OpenTelemetry tracer provider and OTLP export to Langfuse
internally, and the OpenInference ADK instrumentor emits the spans onto it.

Trace attributes map automatically:
- ADK's runner ``user_id`` -> Langfuse trace user
- ADK's session id          -> Langfuse trace session
"""

import os

from langfuse import Langfuse, get_client
from openinference.instrumentation.google_adk import GoogleADKInstrumentor


# https://langfuse.com/integrations/frameworks/google-adk
def setup_telemetry() -> Langfuse:
    """Initialize the Langfuse client and instrument Google ADK.

    Returns the Langfuse client so the caller can flush before exit.
    """
    # Keys/host are passed explicitly (read from os.environ, which main.py has
    # already populated from .env via load_dotenv(override=True)). Instantiating
    # the client sets up the global OTel tracer provider and the Langfuse exporter.
    Langfuse(
        public_key=os.environ["LANGFUSE_PUBLIC_KEY"],
        secret_key=os.environ["LANGFUSE_SECRET_KEY"],
        host=os.environ.get("LANGFUSE_HOST", "http://localhost:3000"),
    )

    GoogleADKInstrumentor().instrument()

    return get_client()
