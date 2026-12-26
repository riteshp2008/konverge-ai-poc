# Agent with Skills: Proof of Concept

An LLM agent that routes each request to a **skill** defined in a Markdown file and answers
with it, calling Python **tools** when the skill needs exact results. It is exposed through a
**FastAPI** service. **Layered guardrails** protect it, a **Streamlit dashboard** lets you
use and monitor it, and **unit tests, integration tests and evals** check every answer
against written acceptance criteria.

Its job is to find the **closest parent company** of a legal entity (plus the ultimate
parent and an entity profile) in the dataset below.

**Stack:** LangChain · OpenAI `gpt-oss` via **Amazon Bedrock** (Converse API) · FastAPI ·
Streamlit · DeepEval (`GEval`) · pytest · ruff · mypy.

---

## Dataset

[`data/entities.csv`](data/entities.csv)

| entity_id | legal_name | country | region_hq | entity_type | parent_id |
|---|---|---|---|---|---|
| E-BLK-INC | BlackRock, Inc. | United States | Americas | Group | – |
| E-BLK-FA | BlackRock Fund Advisors | United States | Americas | Manager | E-BLK-INC |
| E-BLK-IVV | iShares Core S&P 500 ETF | United States | Americas | Fund | E-BLK-FA |
| E-BLK-LUX | BlackRock (Luxembourg) S.A. | Luxembourg | EMEA | ManCo | E-BLK-INC |

`ultimate_parent_id` is blank in the source, so the resolver works it out by walking up
the parent links (it uses the column whenever a value is present).

---

## How a request flows

```mermaid
flowchart LR
    Q[Question] --> IG{Input guardrails<br/>length · sensitive data · injection}
    IG -- blocked --> R1[blocked_input]
    IG --> RT[LLM skill router]
    RT -- no skill fits --> R2[out_of_scope]
    RT --> SK[Skill prompt from Markdown<br/>+ only that skill's tools]
    SK <--> T[Python tools<br/>exact hierarchy lookups]
    SK --> OG{Output guardrails<br/>tool evidence · known ids · no leakage}
    OG -- blocked --> R3[blocked_output]
    OG --> A[answered]
    R1 & R2 & R3 & A --> M[(Interaction store<br/>+ JSONL audit log)]
```

1. **Input guardrails** run first, with no LLM cost.
2. The **router** shows the LLM a catalogue built from every skill's `description` and
   `examples`, and the LLM replies with one skill name or `none`.
3. The **agent loop** runs with that skill's Markdown as the system prompt. Only the tools
   listed in the skill's front matter are bound to the model, and the loop stops after
   `max_agent_steps`.
4. The **tools** return exact JSON from the deterministic hierarchy layer. The LLM never
   works out ownership on its own.
5. **Output guardrails** check the answer, and every interaction is recorded for the
   dashboard.

## Skills are Markdown

```markdown
---
name: closest_parent
description: Find the closest (direct, immediate) parent company of a legal entity...
tools: [search_entities, get_closest_parent]
examples:
  - Who is the parent of iShares Core S&P 500 ETF?
---
# Closest parent
## Procedure
...
## Acceptance criteria
- Names the direct parent's exact legal name as returned by the tool, never a grandparent.
...
```

You add a skill by dropping a new `.md` file into [`skills/`](skills/). The registry checks
at startup that every tool it names exists. The `## Acceptance criteria` bullets are read
by the evals and used as the GEval judging criteria, so a skill's behaviour and its tests
are written in one place.

| Skill | Tools | Answers |
|---|---|---|
| `closest_parent` | `search_entities`, `get_closest_parent` | direct parent |
| `ultimate_parent` | `search_entities`, `get_ownership_chain` | top of group and full chain |
| `entity_profile` | `search_entities`, `get_entity_profile` | attributes, parent, subsidiaries |

## Guardrail layers

| Layer | Guard | Stops |
|---|---|---|
| Input | `InputLengthGuard` | empty or oversized questions |
| Input | `SensitiveDataGuard` | emails, card numbers, AWS keys and SSNs reaching the LLM |
| Input | `PromptInjectionGuard` | attempts to override or reveal the instructions |
| Scope | router `none` | questions no skill covers |
| Scope | per-skill tool binding and pydantic tool args | calls to tools outside the skill, bad arguments |
| Output | `ToolEvidenceGuard` | in-scope answers not backed by a successful tool call |
| Output | `KnownEntityIdGuard` | hallucinated entity ids |
| Output | `InstructionLeakGuard` | echoes of the system prompt or skill text |

---

## Project layout (one responsibility per module)

```
src/konverge_agent/
  domain/          Entity model and errors (no I/O)
  data/            EntityRepository: load the CSV, look up by id
  hierarchy/       HierarchyResolver (parent, chain, children) and EntityNameMatcher (fuzzy)
  skills/          Skill model, Markdown loader, SkillRegistry
  tools/           EntityToolkit: LangChain StructuredTools over the hierarchy layer
  llm/             Bedrock chat-model factory and message-text helper
  agent/           LLMSkillRouter, prompt builder, ToolExecutor, SkillAgent loop
  guardrails/      input and output guards and the GuardrailPipeline
  observability/   InteractionRecord, InteractionStore + JsonlSink, summarize()
  service.py       AgentService: guardrails -> agent -> guardrails -> record
  container.py     composition root (the only place that wires objects together)
  api/             FastAPI schemas, dependencies, routes, app factory
  dashboard/       Streamlit API client, views, entry point
skills/            *.md skill definitions
evals/             golden cases, DeepEval judge adapter, GEval tests
tests/unit/        one test module per component
tests/integration/ HTTP end-to-end tests with a scripted LLM
```

Dependencies point inward (API → service → agent → tools → hierarchy → data → domain).
Components take their collaborators through the constructor, so tests can replace the LLM
with a scripted fake and nothing else changes.

---

## Running it

### 1. Install (Python 3.12+)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install uv
uv pip install -e ".[server,lambda,dashboard,dev]"
cp .env.example .env
```

### 2. AWS Bedrock access

* Turn on model access for **OpenAI gpt-oss** (`openai.gpt-oss-120b-1:0` or
  `openai.gpt-oss-20b-1:0`) in the Bedrock console, in a region that serves it
  (for example `us-west-2`).
* Provide credentials through any standard boto3 source (`aws configure`, `AWS_PROFILE`,
  SSO, environment variables or an instance role).
* Set `AWS_REGION` and, if you want a different model, `KONVERGE_BEDROCK_MODEL_ID` in
  `.env`.

### 3. Start the API and dashboard

```bash
uvicorn konverge_agent.api.app:app --reload            # http://localhost:8000/docs
streamlit run src/konverge_agent/dashboard/app.py      # http://localhost:8501
```

```bash
curl -s localhost:8000/v1/ask -H "content-type: application/json" \
  -d '{"question": "Who is the closest parent of iShares Core S&P 500 ETF?"}'
```

```json
{
  "answer": "The closest parent of iShares Core S&P 500 ETF (E-BLK-IVV) is BlackRock Fund Advisors (E-BLK-FA).",
  "outcome": "answered",
  "skill": "closest_parent",
  "tools_used": ["get_closest_parent"],
  "guardrail": null,
  "latency_ms": 1840.2,
  "request_id": "..."
}
```

| Endpoint | Purpose |
|---|---|
| `POST /v1/ask` | ask a question |
| `GET /v1/skills` | loaded skills, including acceptance criteria |
| `GET /v1/entities` | the reference data |
| `GET /v1/metrics?recent=50` | outcome, skill, tool, guardrail and latency metrics, plus recent requests |
| `GET /health` | liveness, model id and counts |

The dashboard has four tabs: **Chat**, **Monitoring** (KPI tiles, outcome / skill / tool /
guardrail charts and recent interactions), **Skills** and **Data**.

---

## Quality gates

```bash
ruff check . && ruff format --check .   # lint and format
mypy                                    # strict type-check
pytest                                  # unit + integration (offline, no AWS needed)
pytest evals -m eval                    # live Bedrock evals with the DeepEval GEval judge
```

* **Unit tests** cover each component on its own: repository, resolver, matcher, skill
  loader and registry, tools, router, agent loop, every guardrail, metrics, service and
  dashboard client.
* **Integration tests** run the real FastAPI app, container, tools and guardrails, with only
  the LLM replaced by a scripted fake.
* **Evals** ([`evals/golden_cases.yaml`](evals/golden_cases.yaml)) run against Bedrock.
  Each case first gets deterministic checks (routed skill, outcome and required facts such
  as `BlackRock Fund Advisors` / `E-BLK-FA`). Then a **GEval** judge scores the answer
  against the skill's Markdown acceptance criteria (threshold 0.7). The evals skip
  themselves when no AWS credentials are found.

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs lint, mypy and the tests on
every push.

## Deploying to AWS (Terraform)

A one-page architecture and demo walkthrough is in [`docs/demo.html`](docs/demo.html).

The API runs on **AWS Lambda** (Python 3.13, arm64) behind an **API Gateway HTTP API**. The
dashboard stays on your machine and points at the deployed URL.

```text
infra/
  bootstrap/          # one-off: versioned, encrypted, TLS-only S3 bucket for Terraform state
  modules/agent_api/  # Lambda, IAM (least privilege Bedrock), HTTP API, logs, artifact bucket
  envs/dev/           # dev environment: S3 backend, generated API key, module wiring
```

```bash
# 1. Build the Lambda zip from Linux arm64 wheels (Docker is not needed)
python scripts/build_lambda.py

# 2. Create the state bucket (once per account and region)
cd infra/bootstrap && terraform init && terraform apply

# 3. Deploy dev
cd ../envs/dev
terraform init -backend-config="bucket=$(terraform -chdir=../../bootstrap output -raw state_bucket)"
terraform apply

# 4. Point the local dashboard at it
echo "KONVERGE_API_BASE_URL=$(terraform output -raw api_url)" >> ../../../.env
echo "KONVERGE_API_KEY=$(terraform output -raw api_key)"     >> ../../../.env
```

* **Auth**: every `/v1/*` route needs an `X-API-Key` header. Terraform generates the key,
  and `/health` stays open.
* **Observability**: each interaction is logged as structured JSON to CloudWatch
  (`/aws/lambda/konverge-dev-api`). API Gateway access logs and throttling (5 rps, burst 10)
  are also on.
* **Redeploys**: the package is uploaded under a content-addressed S3 key, so `terraform
  apply` updates the Lambda only when the code changes.
* If you sign in with `aws login`, export the credentials first, because Terraform reads
  only standard credentials:
  `eval "$(aws configure export-credentials --format env)"`.

## Configuration

All settings live in [`config.py`](src/konverge_agent/config.py) and can be overridden with
environment variables or `.env` (see [`.env.example`](.env.example)). They use the
`KONVERGE_` prefix, except `AWS_REGION`.
