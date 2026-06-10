# google-adk-langfuse-poc

A minimal [Google ADK](https://google.github.io/adk-docs/) agent whose traces
are exported to a **local self-hosted Langfuse**. The agent has two toy tools
(`get_weather`, `calculator`) so you can see LLM spans and tool spans show up in
Langfuse with zero changes to the agent logic.

## How tracing works

Uses the official [Langfuse + Google ADK integration](https://langfuse.com/integrations/frameworks/google-adk):

- `telemetry.py` instantiates the **Langfuse client**, which configures the
  OpenTelemetry tracer provider and the OTLP export to Langfuse internally, then
  turns on the **OpenInference ADK instrumentor**. The instrumentor auto-emits a
  span for every agent step, LLM call, and tool call — no manual instrumentation
  in `agent.py`.
- `main.py` wraps each run in a Langfuse root span and uses `propagate_attributes`
  for trace-level session and tags. The trace's **user** comes from ADK's runner
  `user_id`; the trace's **input/output** are set explicitly via `set_trace_io`
  so the UI shows the prompt and answer (not ADK's raw runner arguments).

```
ADK agent  ──(OpenInference instrumentor)──▶  Langfuse SDK (OTel)  ──▶  Langfuse
```

## Setup

Requires [`uv`](https://docs.astral.sh/uv/) and a running local Langfuse.

```bash
cp .env.example .env
# then edit .env with your Gemini + Langfuse keys
```

Fill in:

- `GOOGLE_API_KEY` — from https://aistudio.google.com/apikey
- `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` — Langfuse > Settings > API Keys
- `LANGFUSE_HOST` — your local instance (default `http://localhost:3000`)

> `main.py` loads `.env` with `override=True`, so the file takes precedence over
> any stale `LANGFUSE_*` variables already exported in your shell.

## Run

```bash
uv run main.py                     # runs the built-in demo prompts
uv run main.py "what's 18 * 7?"    # single custom prompt
```

Then open Langfuse → **Traces**. You'll see one trace per run named
`credit-card-agent`, attributed to the `credit-card-agent` user, with nested
generation and tool spans.

> **Verifying ingestion locally:** the `/api/public/traces` REST API can lag
> noticeably behind the database. To confirm a trace landed, query ClickHouse
> directly:
> ```bash
> docker compose exec -T clickhouse clickhouse-client --query \
>   "SELECT timestamp, name, user_id FROM traces ORDER BY timestamp DESC LIMIT 10 FORMAT TSV"
> ```

## Files

| File | Role |
| --- | --- |
| `agent.py` | The ADK agent definition and its two tools |
| `telemetry.py` | Initializes the Langfuse client + OpenInference ADK instrumentor |
| `main.py` | Loads env, sets up telemetry, runs prompts, sets trace I/O, flushes |
| `.env.example` | Template for required environment variables |
