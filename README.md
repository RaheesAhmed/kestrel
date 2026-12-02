# Kestrel

[banner.png](banner.png)

Authorized web security assessment agent. LangGraph orchestration, OpenRouter models,
streaming CLI, evidence-backed findings.

## Run

```bash
uv sync
cp .env.example .env          # add OPENROUTER_API_KEY
uv run kestrel
```

## Scope

Every request is validated against `scope.yaml` before it leaves the machine.

```yaml
engagement: my-site
allowed_hosts:
  - example.com
  - "*.example.com"
allowed_schemes: [https]
allowed_methods: [GET, HEAD, OPTIONS]
allow_private: false
```

## Layout

```
src/kestrel/
  config.py        settings
  models.py        OpenRouter model registry
  state.py         graph state
  graph.py         supervisor graph
  agents/          one file per role
  tools/           one file per capability
  context/         token budget and compaction
  prompts/         system and role prompts
  cli/             banner, renderer, chat loop
```

## Commands

```bash
uv run kestrel chat          # interactive session (default)
uv run kestrel scope         # show active scope
uv run kestrel findings      # list findings ledger
uv run kestrel report        # write report.md
```
