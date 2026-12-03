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
> ledger and test suite work end to end. Tool coverage is still growing, and
> interfaces may change without notice.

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

- Expert role prompts: output contracts, evidence standard and severity rubric shared
  by every specialist
- Three-layer engagement memory: SQLite thread checkpoints, a rolling summary, and a
  per-engagement long-term file (assets, lessons, episodes) injected as a capped brief
  on the first turn
- Memory tools: `recall_memory`, `remember_asset`, `remember_lesson`; a `finish` node
  records each turn deterministically with no extra model call
- Skill playbooks loaded on demand with `load_skill`, indexed per role in every prompt
- Rolling-summary context middleware with tool-output shrinking against a token budget
- Fallback model, request and LLM timeouts, retries and capped output tokens
- Shared bounded HTTP client, parallel tool execution, and per-turn token/cost metering
  with a `/usage` breakdown
- Redacted traces: cookies, tokens and API keys are masked before they hit disk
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
- Per-thread JSONL trace of every route, tool call and result, with secrets redacted
- DNS lookups for A, AAAA, CNAME, MX, TXT and NS records
- Findings ledger in JSONL with severity validation, plus JSON and SARIF exports
- Markdown report writer
- Rich CLI: wordmark banner, spinner, interactive prompt with history, slash commands
- 80 tests covering scope, approval, summarization, memory, skills, routing, metering,
  sessions and the ledger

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

Set a second model as a fallback. If the primary fails after its retries, the chain
hands the same request to the fallback instead of aborting the run:

```ini
KESTREL_FAST_MODEL=groq:openai/gpt-oss-20b
KESTREL_FALLBACK_MODEL=openai:gpt-4o-mini
KESTREL_LLM_TIMEOUT=60
KESTREL_LLM_RETRIES=2
KESTREL_MAX_OUTPUT_TOKENS=4096
```

Set `KESTREL_PRICE_INPUT` and `KESTREL_PRICE_OUTPUT` (USD per million tokens) to
price any model missing from the built-in table. Known models are priced
automatically; the per-turn line shows input tokens, output tokens, estimated cost
and elapsed time, and `/usage` breaks the total down by model.

`KESTREL_MEMORY_BRIEF_TOKENS` caps the engagement brief injected on the first turn of a
thread (default 600).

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
| `/usage` | token and cost totals by model |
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
supervisor when it stops calling tools. A step budget ends runaway loops. When the
supervisor finishes, a `memory` node records the turn before the graph ends.

## Context and cost control

Every model call passes through the same middleware. Tool outputs over 2,000
characters are shrunk to head and tail excerpts. When the transcript exceeds
`KESTREL_CONTEXT_BUDGET` tokens, older messages are folded into a rolling summary
carried on the graph state, so long assessments stay inside the window without
losing earlier findings or scope decisions. Summarisation calls are metered and
traced like any other model call.

Independent tool calls in one turn run concurrently. All outbound traffic shares a
single client with connection limits, no redirect following, a request timeout and
capped response bodies.

## Memory

Kestrel keeps three layers of memory per engagement:

1. **Thread state** in SQLite checkpoints, so `/resume` continues exactly where the
   session stopped.
2. **Rolling summary** on graph state when the transcript outgrows the budget.
3. **Engagement memory** in `.kestrel/memory/<engagement>.json`: host facts, lessons
   from failed or ruled-out tests, and a short episode per turn. A capped brief is
   injected once at the start of each thread and can be read in full with
   `recall_memory`.

The `finish` node writes an episode deterministically from the transcript — request,
tools used with targets and status, outcome, and findings — so memory updates at no
extra model cost. Writes are atomic, deduplicated, capped, and redacted; a corrupt file
is quarantined and recreated.

## Skills

`src/kestrel/skills/` ships Markdown playbooks for headers, surface mapping, OpenAPI and
JS discovery, authentication and sessions, XSS, SQLi, access control, SSRF, CSRF,
GraphQL, false-positive triage and report evidence. Each role prompt lists only its own
skills; the specialist loads one with `load_skill` when a test calls for it, keeping the
base prompt small.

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
  memory/          engagement store, brief, deterministic capture, agent tools
  skills/          Markdown playbooks and the load_skill tool
  context/         token estimation, tool shrinking, rolling-summary middleware
  prompts/         system prompt and one prompt per role
  cli/             banner, renderer, prompt, chat loop, commands
  costs.py         model price table, usage meter, cost formatting
  exports.py       JSON and SARIF serialisation of the ledger
  sessions.py      thread index for /threads and /resume
  trace.py         per-thread JSONL event trace with secret redaction
tests/             scope, approval, summarization, routing, metering, ledger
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
- [x] Expert prompts and rolling-summary context middleware
- [x] Three-layer engagement memory with a first-turn brief
- [x] On-demand skill playbooks per role
- [x] Fallback model, retries, timeouts and usage/cost metering
- [x] Redacted traces, parallel tools and CI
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
