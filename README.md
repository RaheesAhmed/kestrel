# Kestrel

<p align="center">
  <img src="banner.png" alt="Kestrel — authorized web security assessment agent" width="100%">
</p>

<p align="center">
  <a href="#roadmap"><img alt="status" src="https://img.shields.io/badge/status-under%20construction-orange"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.11%2B-3776AB">
  <img alt="langgraph" src="https://img.shields.io/badge/langgraph-1.x-1C3C3C">
  <img alt="uv" src="https://img.shields.io/badge/uv-managed-DE5FE9">
</p>

<p align="center">
  Multi-agent web security assessment in your terminal.<br>
  A LangGraph supervisor routes work to four specialists. Every request passes a
  deterministic scope guard. Every message, tool call and result streams to the CLI.
</p>

> [!WARNING]
> **Under construction.** The supervisor loop, scope guard, streaming CLI, findings
> ledger and test suite work end to end. Tool coverage and packaging are still being
> built, and interfaces may change without notice.

## Why another security agent

Most "AI pentesters" are a chat box with a system prompt. Kestrel keeps the model and
the boundary separate:

- **Authorization is code, not a prompt.** Tools check the engagement scope before a
  packet leaves the machine. If the model asks for an out-of-scope host, the tool
  refuses and the agent sees the refusal.
- **Evidence over vibes.** Findings are written to a ledger only after a reproducing
  request. The report is generated from the ledger.
- **Nothing hidden.** Supervisor routing, subagent output, tool arguments and tool
  results are all rendered while they happen.
- **Provider-agnostic.** OpenRouter, OpenAI, Anthropic, Google, Groq, Ollama or any
  OpenAI-compatible endpoint, selected by one setting.

## Features

- Supervisor graph that hands each task to `recon`, `web`, `analyst` or `reporter`
- Namespaced streaming so subagent tokens are labelled with their role
- Reasoning models (Groq gpt-oss, OpenRouter reasoning) stream their thinking
  in a dimmed phase before the answer
- Answers render as live Markdown while they stream, then reprint as a clean block
- Scope guard: host allowlist with wildcards, scheme/method allowlists, per-host
  request budget, private-address policy
- Bounded HTTP client that never follows redirects and caps response bodies
- Authenticated session testing with an in-memory cookie jar (`session_request`)
- OpenAPI/Swagger discovery and JavaScript bundle endpoint extraction
- Approval gate: state-changing requests pause for an operator y/N before sending
- SQLite checkpointing with `/threads` and `/resume` so sessions survive restarts
- Per-thread JSONL trace of every route, tool call and result
- DNS lookups for A, AAAA, CNAME, MX, TXT and NS records
- Findings ledger in JSONL with severity validation, plus JSON and SARIF exports
- Markdown report writer
- Context compaction against a token budget
- Rich CLI: wordmark banner, spinner, interactive prompt with history, slash commands
- 26 tests covering scope, approval, compaction, routing, sessions and the ledger

## Quickstart

```bash
git clone https://github.com/RaheesAhmed/kestrel.git
cd kestrel
uv sync
cp .env.example .env              # add one provider key
cp scope.example.yaml scope.yaml  # set your target
uv run kestrel
```

Python 3.11+ and [uv](https://docs.astral.sh/uv/) are the only requirements.

## Configure a model

One setting selects the provider. The `provider:` prefix always wins, and the matching
SDK reads its own key from the environment.

```ini
KESTREL_MODEL=openrouter:anthropic/claude-sonnet-4.5   # OPENROUTER_API_KEY
KESTREL_MODEL=groq:openai/gpt-oss-120b                 # GROQ_API_KEY
KESTREL_MODEL=openai:gpt-4o-mini                       # OPENAI_API_KEY
KESTREL_MODEL=anthropic:claude-sonnet-4-5              # ANTHROPIC_API_KEY
KESTREL_MODEL=google:gemini-2.5-flash                  # GOOGLE_API_KEY
KESTREL_MODEL=ollama:llama3.2                          # no key
```

`KESTREL_API_KEY` overrides any of them. For a self-hosted or OpenAI-compatible
server, set `KESTREL_BASE_URL` and point the spec at `openai:`.

## Usage

```bash
uv run kestrel            # interactive session (default)
uv run kestrel chat       # same, explicit
uv run kestrel scope      # show the active scope
uv run kestrel findings   # list the findings ledger
uv run kestrel report     # print the written report
uv run kestrel export     # write findings.json and findings.sarif
```

Inside the session:

| Command | Purpose |
| --- | --- |
| `/help` | list commands |
| `/scope` | show scope and its path |
| `/findings` | list the ledger |
| `/report` | print the latest report |
| `/export` | write findings.json and findings.sarif |
| `/threads` | list saved threads |
| `/resume <id>` | switch to a saved thread |
| `/trace` | show the session trace file |
| `/new` | start a fresh thread |
| `/clear` | clear the screen |
| `/exit` | leave |

Anything else is delegated by the supervisor.

## Scope is enforced in code

```yaml
engagement: my-site
allowed_hosts:
  - example.com
  - "*.example.com"
schemes: [https]
methods: [GET, HEAD, OPTIONS]
allow_private: false
max_requests_per_host: 200
confirm_methods: [POST, PUT, PATCH, DELETE]
```

Before each request the tools check the host against the allowlist, enforce the scheme
and method lists, refuse private or loopback addresses unless `allow_private` is true,
and stop after the per-host budget. Denials are returned to the agent as tool output.

Requests using a `confirm_methods` method pause the graph and ask the operator. Approve
to send; refuse and the agent receives a `DENIED` tool result and can try another path.

## Architecture

```text
                    ┌────────────┐
     user ─────────▶│ supervisor │──── route: recon | web | analyst | reporter | finish
                    └─────┬──────┘
                          │ task message
      ┌───────────────────┼───────────────────┬──────────────────┐
      ▼                   ▼                   ▼                  ▼
  ┌────────┐          ┌───────┐          ┌─────────┐        ┌──────────┐
  │ recon  │          │  web  │          │ analyst │        │ reporter │
  └───┬────┘          └───┬───┘          └────┬────┘        └────┬─────┘
      └───────────── tool node (scope-guarded) ────────────────┘
                          │
            http · dns · findings · report
```

Each specialist is its own LangGraph subgraph with a bound tool set. The supervisor
reads the transcript, picks one specialist, and the specialist returns to the
supervisor when it stops calling tools. A step budget ends runaway loops.

## Project layout

```text
src/kestrel/
  config.py        settings and paths
  models.py        provider-agnostic model factory
  state.py         shared graph state
  graph.py         supervisor graph assembly
  streaming.py     custom stream events for the CLI
  agents/          supervisor, worker subgraph, streaming tool node
  tools/           scope guard, http client, sessions, discovery, findings, report
  context/         token estimation and compaction
  prompts/         system prompt and one prompt per role
  cli/             banner, renderer, prompt, chat loop, commands
  exports.py       JSON and SARIF serialisation of the ledger
  sessions.py      thread index for /threads and /resume
  trace.py         per-thread JSONL event trace
tests/             scope, compaction, routing, models, ledger
```

## Development

```bash
uv run pytest
uv run ruff check .
```

## Roadmap

- [x] Supervisor and four specialist subgraphs with streamed output
- [x] Deterministic scope guard and bounded HTTP client
- [x] Findings ledger and report writer
- [x] Provider-agnostic model factory
- [x] Session persistence with a SQLite checkpointer
- [x] Human approval interrupts for state-changing requests
- [x] Authentication and session testing tools
- [x] OpenAPI and JavaScript bundle analysis
- [x] JSON and SARIF export
- [x] Test suite for the core pieces
- [ ] Packaging and a first tagged release

## Contributing

Issues and pull requests are welcome, especially new tools that respect the scope
guard contract. Run the tests and linter before opening a PR.

## Disclaimer

Kestrel is for authorized security testing only. Use it against systems you own or
have written permission to assess. The authors are not responsible for misuse.

## License

MIT. See [LICENSE](LICENSE).
