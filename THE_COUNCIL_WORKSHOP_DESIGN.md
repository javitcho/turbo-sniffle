# The Council — Workshop Design

## Concept

A multi-agent system where raw ideas are brought before a council of adversarial perspectives. Ideas that survive structured scrutiny from incompatible contexts get elevated to a pitch. Ideas that don't go back to the drawing board — with a directive.

The core insight: the interesting output isn't always the surviving idea. It's the debate transcript. The system teaches that multi-agent value comes from **structured disagreement producing emergence** — ideas that neither agent could have produced alone.

This is grounded in a real design principle: each Councillor perspective carries an irreconcilable context (budget, values, feasibility). They're not tools — they're perspectives. The Wittgenstein framing: each agent only knows its own "scarab in the box." The abstraction emerges through negotiation, not lookup.

---

## Workshop Arc

Two one-hour sessions. Attendees configure a working multi-agent system from a pre-built skeleton. The domain (what kind of ideas?) is theirs to set. The architecture is what they learn.

**Session 1 — Why and How:** interface contracts, agent communication, the Councillor
**Session 2 — Best Practices:** the Coordinator, structured output, routing, error handling, token budgeting

---

## Agents (4 total)

| Agent | Built by | Role |
|---|---|---|
| **Coordinator** | Partially pre-built | Entry point: validates input, routes between agents, aggregates verdicts, manages loop |
| **Generator** | Pre-built | Produces 2 raw ideas given a theme + any coordinator directive |
| **Councillor** | Attendees build | Challenges ideas from multiple perspectives via skill files |
| **Pitch Writer** | Pre-built | Turns surviving idea into a one-pager |

The Councillor is the star of Session 1. The Coordinator is the star of Session 2.

---

## The Loop

```
User prompt (theme)
        │
        ▼
   Coordinator ──► validates input                        (1 request)
                   │
                   ├── degenerate? (gibberish, off-topic) ──► reject + prompt again
                   │
                   └── valid ──► Generator
                                    │
                                    ▼
                              [idea_1, idea_2]             (1 request)
                                    │
                                    ▼
                              Councillor ──► per-perspective verdicts
                              (per idea)     { budget, values, feasibility }  (2 requests)
                                    │
                                    ▼
                              Coordinator ──► aggregates verdicts             (1 request)
                                    │
                                    ├── any idea majority PASS? ──► Pitch Writer ──► done
                                    │
                                    └── all KILLED or mixed? ──► back to Generator
                                                                  with directive
                                                                  (max 2 rounds total)
```

**Per round: 5 requests. Fits within 5 RPM with pacing.**

**Max 2 rounds.** After 2 rounds, the Coordinator surfaces the best survivor regardless of verdict, or reports that no viable idea was found.

---

## The Councillor + Skills

One agent, all skill files loaded simultaneously. This is the **batched** implementation of the "incompatible contexts" pattern.

```
skills/
  budget.md        → pre-built with placeholder: "### YOUR BUDGET CONSTRAINT\n[Add here: budget, team size, timeline]"
  values.md        → pre-built with placeholder: "### YOUR VALUES CONSTRAINT\n[Add here: what your org won't compromise on]"
  feasibility.md   → pre-built with placeholder: "### YOUR FEASIBILITY CONSTRAINT\n[Add here: stack, users, known limitations]"
```

Attendees fill in the placeholders — they're encoding *their* constraints. The system prompt is also pre-built with a placeholder section:

```
### YOUR COUNCILLOR PERSONA
[Add here: how aggressive should this reviewer be? What's the default tone?
What domain expertise does it bring?]
```

The Councillor loads all skill files in a single call and returns a structured verdict per perspective:

```json
{
  "idea_1": {
    "budget":      { "verdict": "KILL", "reason": "requires ML infra we don't have" },
    "values":      { "verdict": "PASS", "reason": "fully open source, no ads" },
    "feasibility": { "verdict": "FLAG", "reason": "doable but needs a 4th engineer" }
  },
  "idea_2": {
    "budget":      { "verdict": "PASS", "reason": "fits within $50k envelope" },
    "values":      { "verdict": "PASS", "reason": "aligned with open source mandate" },
    "feasibility": { "verdict": "PASS", "reason": "team has done this before" }
  }
}
```

**The output validator is mandatory before handing to the Coordinator.** If the Councillor returns malformed output (missing fields, wrong verdict values, unparseable JSON), the validator catches it and the system does not silently proceed. This is a core lesson: inter-agent contracts must be enforced at the boundary, not assumed.

**The pragmatic vs. pure tradeoff — a discussion moment:**
The conceptually pure version runs the Councillor once per skill file, so each perspective truly cannot see the others. The batched version holds all perspectives simultaneously. In production you'd choose based on rate limits, cost, and how much perspective contamination matters for your domain. For this workshop, batched is the right call — the skill files still encode incompatible contexts and the insight still lands.

---

## The Coordinator — Partial Build

**Pre-built:** class scaffolding, input validation (degenerate request detection), session state, Pitch Writer handoff, max-round enforcement

**Attendees build:**
- Structured output parsing (extract verdict signals + reasons from Councillor output)
- Aggregation logic (how many KILLs = eliminated? majority rule?)
- Routing logic (advance to Pitch Writer / send back to Generator with directive / surface best survivor)
- Graceful fallback on malformed Councillor output (coordinator never crashes)
- Token budget tracking across the session

The Coordinator is the hub. All inter-agent communication flows through it. No agent talks to another directly.

---

## Best Practices Coverage

| Practice | Session | Where it appears |
|---|---|---|
| Interface contracts | 1 | Councillor output schema enforced before Coordinator receives it |
| Structured outputs | 1 | Councillor returns typed JSON: `PASS/FLAG/KILL` + reason per perspective |
| Output validation | 1 | Validator catches malformed Councillor output at the boundary |
| Skill files as context | 1 | Councillor loads constraint files — attendees write these |
| Agent communication | 1 | How messages pass between Generator → Councillor → Coordinator |
| Stop / start signals | 1 | Loop continues or halts based on structured signals, not text parsing |
| Input validation | 2 | Coordinator rejects degenerate prompts before entering the loop |
| Structured output parsing | 2 | Coordinator extracts signals from Councillor JSON |
| Aggregation + routing | 2 | Coordinator decides advance / revise / surface best |
| Directed re-generation | 2 | Coordinator tells Generator *why* ideas failed, not just to retry |
| Error handling | 2 | Malformed output, empty responses, unexpected verdict values |
| Token budgeting | 2 | Track tokens per agent per round; enforce session-level budget cap |
| Circuit breaker | 2 | Max 2 rounds, independent of model output |
| Observability | 2 | Per-idea, per-perspective verdict trace — color coded |

---

## What Attendees Build Per Session

### Session 1 — Why and How

The session answers two questions: *why* do multi-agent systems exist, and *how* do two agents actually communicate.

**They build:**
- Councillor system prompt (pre-built with persona placeholder — they fill it in)
- Skill files: budget.md, values.md, feasibility.md (pre-built with constraint placeholders — they fill them in)
- Output validator (structural check: are all required fields present? are verdict values legal?)

**The code teaches:**
- How to call a model and pass structured context (skill files appended to system prompt)
- How to enforce an output contract at the agent boundary
- What `stop_reason` means and why you check it before doing anything with the response
- What a handoff looks like in practice: one agent's output becomes the next agent's input, explicitly, with no shared memory

**Stretch:** add a 4th skill file perspective of their choice

---

### Session 2 — Best Practices

The session answers: *how do you build a multi-agent system that doesn't fall apart.*

**They build:**
- Structured output parser for Councillor verdicts (extract, validate, handle edge cases)
- Aggregation logic (majority rule, or custom threshold)
- Routing logic (advance / back-loop with directive / surface best survivor)
- Token budget tracker (count tokens per call, enforce session cap before each request)
- Error handling for malformed Coordinator output (graceful degradation, not crash)

**Stretch:** discussion + optional code contrast of centralized vs. decentralized aggregation (does the Councillor weight its own verdicts, or does the Coordinator aggregate blindly?)

---

## Key Discussion Moments

### Session 1 — Why multi-agent at all?

The scarab is one reason. Walk through all of them:

**1. Incompatible contexts (the scarab)**
> "The Budget Realist cannot fully hold the Values Checker's context without losing its grounding in budget reality. The tension is structural. The good idea lives in the negotiation between them, not inside any one agent."

**2. Compute parallelism**
> "In a rate-limit-free world, the Councillor perspectives run simultaneously. Each is a separate thread of reasoning. Multi-agent is also a compute architecture — you're buying parallelism by splitting work."

**3. Divide and conquer**
> "The Generator doesn't know how to evaluate. The Councillor doesn't know how to pitch. Specialization reduces the cognitive load on each agent and makes each one better at its job. A single agent doing all of this would be mediocre at all of it."

**4. Different task requirements**
> "Some tasks need creativity (Generator: high temperature, no filter). Some need rigor (Councillor: structured output, adversarial). You cannot set one temperature that serves both. Separate agents means separate configurations."

**5. The litmus test**
> "Did the agents produce something neither could have alone? If yes — you needed multiple agents. If no — you needed a tool."

---

### Session 1 — The pragmatic vs. pure tradeoff
> "What would you lose by running each skill file as a completely separate agent? What would you gain? When does that tradeoff flip?"

---

### Session 2 — The transcript insight
> "The final pitch is the deliverable. But the debate transcript is the insight. The system sometimes won't produce a surviving idea. That's not failure — reading the argument teaches you something about your own constraints you hadn't articulated before."

---

### Session 2 — Centralized vs. decentralized aggregation
> "Should the Councillor decide its own weight — 'my budget verdict should count double because budget is existential for us' — or should the Coordinator aggregate all verdicts blindly with equal weight?"
No need to implement both. Just enough to spark the design instinct.

---

## Design Principle (Workshop Thesis)

> Multi-agent systems exist on a spectrum from **divide & conquer** (parallelism, specialization) to **structured disagreement as a reasoning engine** (tension, negotiation, emergence).

The Council lives at the structured disagreement end — but the pipeline shape (Coordinator → Generator → Councillor → Coordinator → Pitch Writer) is also divide & conquer. Both patterns are present. The workshop teaches attendees to see the seam between them.

---

## Constraints

**Model:** Gemini free tier — 5 requests per minute hard limit.
This drove the batched Councillor decision and the 2-idea limit per round. Best practices in this workshop are intentionally model-agnostic — structured outputs, interface contracts, token budgeting, and error handling apply regardless of provider.

**Ideas per round:** 2
**Max rounds:** 2
**Requests per round:** ~5 (Coordinator validate → Generator → Councillor ×2 → Coordinator aggregate)

---

## Repo Specification

### Stack
- **Language:** Python 3.11+
- **LLM SDK:** `google-genai` (official Gemini Python SDK)
- **CLI output:** `rich` (color-coded trace, panels, progress)
- **Config/env:** `python-dotenv`
- **No other dependencies** — keep setup frictionless for non-coders

---

### Branching Strategy

**One source of truth: `main`**

`main` contains the full working solution. Solution blocks are wrapped in tagged comments:

```python
# ##SOLUTION_START: councillor_output_validator##
def validate_councillor_output(raw: dict) -> bool:
    required_keys = {"verdict", "reason"}
    ...
# ##SOLUTION_END: councillor_output_validator##
```

Two workshop branches are generated by a script (`scripts/branch.py`) that:
1. Strips everything between `SOLUTION_START` / `SOLUTION_END` tags
2. Inserts a `# TODO:` block with the tag name as a hint
3. Commits the result to the target branch

**Branches:**
- `main` — full solution, never handed to attendees
- `session-1` — Councillor TODOs only (skill files + system prompt placeholder + output validator)
- `session-2` — session-1 complete + Coordinator TODOs (parser, aggregation, routing, token budget, error handling)

To regenerate branches after editing main:
```bash
python scripts/branch.py --target session-1
python scripts/branch.py --target session-2
```

---

### Directory Structure

```
the-council/
│
├── README.md                  # setup + quickstart
├── .env.example               # GEMINI_API_KEY=
├── requirements.txt           # google-genai, rich, python-dotenv
│
├── main.py                    # CLI entrypoint
│
├── council/
│   ├── __init__.py
│   ├── models.py              # dataclasses: Idea, Verdict, CouncilSession, RouteSignal
│   ├── loop.py                # the main agentic loop (called by main.py)
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py            # BaseAgent: Gemini client setup, _call(), token counting
│   │   ├── coordinator.py     # PARTIAL BUILD — TODOs in session-2
│   │   ├── generator.py       # PRE-BUILT
│   │   ├── councillor.py      # BUILD IN SESSION 1 — TODOs: system prompt, skill loader, output validator
│   │   └── pitch_writer.py    # PRE-BUILT
│   │
│   ├── skills/
│   │   ├── budget.md          # placeholder: "### YOUR BUDGET CONSTRAINT\n[Add here...]"
│   │   ├── values.md          # placeholder: "### YOUR VALUES CONSTRAINT\n[Add here...]"
│   │   └── feasibility.md     # placeholder: "### YOUR FEASIBILITY CONSTRAINT\n[Add here...]"
│   │
│   └── trace.py               # rich-based CLI trace: round panels, verdict colors, token totals
│
├── scripts/
│   └── branch.py              # reads SOLUTION tags, generates session branches
│
└── sessions/                  # saved session JSON (gitignored)
```

---

### Key File Responsibilities

**`council/models.py`** — pure dataclasses, no LLM logic
```python
@dataclass
class Verdict:
    perspective: str          # "budget" | "values" | "feasibility"
    signal: str               # "PASS" | "FLAG" | "KILL"
    reason: str

@dataclass
class IdeaResult:
    idea_id: str
    text: str
    verdicts: list[Verdict]
    score: int                # computed: PASS=2, FLAG=1, KILL=0

@dataclass
class RouteSignal:
    action: str               # "advance" | "regenerate" | "surface_best" | "reject_input"
    directive: str | None     # message back to Generator if regenerating
    winner: IdeaResult | None # set when action == "advance" or "surface_best"

@dataclass
class CouncilSession:
    session_id: str
    theme: str
    rounds: list              # list of round dicts for trace + saving
    token_budget: int
    tokens_used: int
    final_pitch: str | None
```

**`council/agents/base.py`** — shared Gemini client, `_call()` wrapper that returns `(response_text, tokens_used)`, rate-limit sleep (12s between calls to respect 5 RPM)

**`council/agents/councillor.py`** — session-1 TODO blocks:
1. `_load_skills()` — reads skill files, appends to system prompt
2. `_build_system_prompt()` — assembles prompt with persona placeholder + loaded skills
3. `validate_output()` — checks JSON shape before returning to loop

**`council/agents/coordinator.py`** — session-2 TODO blocks:
1. `validate_input()` — calls Gemini to check if theme is coherent; returns `RouteSignal(action="reject_input")` if not
2. `parse_councillor_output()` — extracts `IdeaResult` list from raw Councillor JSON; graceful fallback on malformed
3. `aggregate_verdicts()` — scores each idea; determines majority
4. `route()` — returns `RouteSignal` based on scores + round count
5. `_check_token_budget()` — raises `BudgetExceeded` before each call if over limit

**`council/loop.py`** — orchestrates the full loop, calls agents in order, passes outputs explicitly (no shared state), enforces max 2 rounds, calls `trace.py` at each step

**`council/trace.py`** — pre-built, rich panels:
- Green panel: PASS verdict
- Yellow panel: FLAG verdict  
- Red panel: KILL verdict
- Blue panel: round summary (token count, routing decision)
- Final panel: pitch or "no viable idea found"

---

### Session TODO Map

| File | TODO tag | Session |
|---|---|---|
| `councillor.py` | `councillor_skill_loader` | 1 |
| `councillor.py` | `councillor_system_prompt` | 1 |
| `councillor.py` | `councillor_output_validator` | 1 |
| `coordinator.py` | `coordinator_input_validator` | 2 |
| `coordinator.py` | `coordinator_output_parser` | 2 |
| `coordinator.py` | `coordinator_aggregation` | 2 |
| `coordinator.py` | `coordinator_routing` | 2 |
| `coordinator.py` | `coordinator_token_budget` | 2 |
| `skills/budget.md` | (placeholder text) | 1 |
| `skills/values.md` | (placeholder text) | 1 |
| `skills/feasibility.md` | (placeholder text) | 1 |

**Session-1 branch:** only councillor TODOs + skill file placeholders. Coordinator, Generator, Pitch Writer, loop, trace all pre-built and running.

**Session-2 branch:** councillor complete (copied from session-1 solution). Coordinator TODOs active. Running `python main.py` with session-1 complete gives a working but unguarded loop — the coordinator passes everything through. Session-2 adds the intelligence.

---

### Quickstart (README shape)

```bash
git clone [REPO] && cd the-council
pip install -r requirements.txt
cp .env.example .env
# add your GEMINI_API_KEY to .env

# verify setup
python main.py --theme "tools for remote teams"

# you're ready if you see the Council trace output
```

**"You're ready if..."** checkpoint: the Generator produces 2 ideas and the (stub) Councillor returns placeholder verdicts. The loop completes one round and exits. No crashes.
