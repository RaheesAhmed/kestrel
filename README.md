# Kestrel

Authorized web security assessment agent. LangGraph orchestration, provider-agnostic
models, streaming CLI, evidence-backed findings.

## Run

```bash
uv sync
cp .env.example .env          # add a key
uv run kestrel
```

## Models

Any provider that LangChain supports, selected by one setting. The `provider:` prefix
always wins; the matching SDK key is read from the environment by that package.

```ini
KESTREL_MODEL=openrouter:anthropic/claude-sonnet-4.5   # OPENROUTER_API_KEY
KESTREL_MODEL=groq:openai/gpt-oss-120b                 # GROQ_API_KEY
KESTREL_MODEL=openai:gpt-4o-mini                       # OPENAI_API_KEY
KESTREL_MODEL=anthropic:claude-sonnet-4-5              # ANTHROPIC_API_KEY
KESTREL_MODEL=google:gemini-2.5-flash                  # GOOGLE_API_KEY
KESTREL_MODEL=ollama:llama3.2                          # no key
```

`KESTREL_API_KEY` overrides any of them. OpenAI-compatible servers work too:

```ini
KESTREL_BASE_URL=http://localhost:8000/v1
KESTREL_API_KEY=sk-...
KESTREL_MODEL=openai:my-local-model
```

## Scope

Every request is validated against `scope.yaml` before it leaves the machine.

```yaml
engagement: my-site
allowed_hosts:
  - example.com
  - "*.example.com"
schemes: [https]
methods: [GET, HEAD, OPTIONS]
allow_private: false
```

## Layout

```
src/kestrel/
  config.py        settings
  models.py        provider-agnostic model factory
  state.py         graph state
  graph.py         supervisor graph
  agents/          supervisor, worker, tool node
  tools/           scope guard, http, dns, findings, report
  context/         token budget and compaction
  prompts/         system and role prompts
  cli/             banner, renderer, chat loop
```

## Commands

```bash
uv run kestrel chat          # interactive session (default)
uv run kestrel scope         # show active scope
uv run kestrel findings      # list findings ledger
uv run kestrel report        # print the written report
```
