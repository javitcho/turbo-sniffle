# The Council — Implementation Brief

*Status: fully implemented and running. This document covers what exists, how it works, and what attendees build in each session — for use in completing the workshop proposal.*

---

## What It Is

The Council is a multi-agent idea evaluation system. A user provides a theme. The system generates two ideas, routes them through a structured council of perspectives (budget, values, feasibility), and either advances a surviving idea to a pitch or loops back to the generator with a directive explaining what failed. After two rounds it surfaces the best available idea regardless.

The core teaching point: multi-agent value comes from structured disagreement producing emergence. The output is not just the pitch — it's the debate transcript. Reading the verdicts teaches something about your own constraints you hadn't fully articulated.

---

## System Architecture

### Agents (4 total)

| Agent | File | Role | Built how |
|---|---|---|---|
| **Coordinator** | `council/agents/coordinator.py` | Entry point: validates input, builds routing prompt, aggregates verdicts via model call, manages loop state | Partial build — attendees fill in prompts and implement parsing/routing in session 2 |
| **Generator** | `council/agents/generator.py` | Produces 2 raw ideas given a theme + optional directive | Pre-built |
| **Councillor** | `council/agents/councillor.py` | Loads skill files, evaluates both ideas across all perspectives in one call, returns structured JSON verdicts | Skeleton — attendees build skill loader, system prompt, and output validator in session 1 |
| **Pitch Writer** | `council/agents/pitch_writer.py` | Turns a surviving idea + its verdicts into a structured one-pager | Pre-built |

### Data Models (`council/models.py`)

```python
Verdict         # perspective: str, signal: "PASS"|"FLAG"|"KILL", reason: str
IdeaResult      # idea_id, text, verdicts: list[Verdict], score: int (PASS=2, FLAG=1, KILL=0)
RouteSignal     # action: "advance"|"regenerate"|"surface_best"|"reject_input", directive, winner
CouncilSession  # session_id, theme, rounds, token_budget, tokens_used, final_pitch
```

Agents communicate exclusively through these dataclasses. No shared state, no globals. Each agent's output becomes the next agent's explicit input.

### The Loop (`council/loop.py`)

```
User prompt (theme)
        │
        ▼
   Coordinator.validate_input()          — model call, JSON mode
        │
        ├── reject_input ──► show rejection, exit
        │
        └── valid ──► for round in [1, 2]:
                           │
                           ▼
                      Generator.generate(theme, directive?)    — model call, JSON mode
                           │
                           ▼
                      Councillor.evaluate(idea_1, idea_2)     — model call, JSON mode
                           │
                           ▼
                      Coordinator.parse_councillor_output()   — cleans invalid signals
                           │
                           ▼
                      Coordinator.route()                     — model call, JSON mode
                           │
                           ├── advance ──► PitchWriter.write_pitch(winner) ──► done
                           ├── regenerate ──► back to Generator with directive
                           └── surface_best ──► PitchWriter.write_pitch(best) ──► done
                    (after 2 rounds with no advance: surface_best regardless)
```

**Requests per round: ~4** (validate_input runs once before the loop). With the 4-second courtesy sleep between calls, a single-round session takes approximately 20 seconds.

---

## Technical Stack

| Concern | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Workshop audience, minimal friction |
| LLM SDK | `google-genai` (official) | Not `google-generativeai` (deprecated) |
| Model | `gemini-3.1-flash-lite` | Capable, fast, cost-effective |
| CLI output | `rich` | Color-coded panels, no extra config |
| Config | `python-dotenv` | Standard, attendees just edit `.env` |
| JSON output | `response_mime_type="application/json"` | Native JSON mode — no parsing of free-text |

### Key Implementation Decisions

**Batched Councillor (not per-perspective agents)**
The design calls for three perspectives (budget, values, feasibility). The architecturally pure version would run each as a separate agent so perspectives cannot see each other. The implemented version loads all three skill files into one Councillor call. This was chosen for rate-limit reasons (Gemini free tier: 5 RPM) and reduces one round from 5–6 requests to ~4. The pedagogical tradeoff is explicitly discussed in Session 1.

**Model-based routing (not hardcoded)**
The Coordinator's `route()` method makes a real model call. It sends all Councillor verdicts with reasons to the model and asks it to reason like a product strategist — using reason quality, not just signal counts. A hardcoded `aggregate_verdicts()` method is kept in the file as a reference implementation for the Session 2 discussion on centralized vs. decentralized aggregation.

**JSON mode throughout**
Every model call uses `response_mime_type="application/json"`. This enforces the output schema at the API level, not by parsing free-text. The Councillor's output validator (`_validate_output`) is a second layer that checks structural correctness before any downstream code touches the data.

**Google Search grounding (Councillor)**
The Councillor's `evaluate()` call has grounding set up in the code (currently commented out — the API was refusing the grounding + JSON mode combination on the day of implementation). The validator already handles the array-wrapping behavior grounding introduces (`if isinstance(data, list): data = data[0]`). The feasibility skill file instructs the model to consider competitors; this works via training knowledge even without live grounding.

**Fallback-safe TODO structure**
Every solution block is followed by a syntactically valid fallback (e.g., `return ""`, `return True`, `return`). This means the session branch files — generated by stripping solution blocks — are importable and run without crashing even before attendees fill anything in. Wrong results, not crashes.

---

## Session 1 — Why and How

**Duration:** 1 hour  
**Focus:** Why do multi-agent systems exist? How do two agents actually communicate?

### What Attendees Build

**1. Councillor skill files** (`council/skills/budget.md`, `values.md`, `feasibility.md`)

Each file has a pre-written explanation of its perspective and a clearly marked fill-in section:

```
### YOUR CONSTRAINT (fill this in)
> What is your budget, team size, and timeline?
> Example: "Max $50k, 2 engineers, 3 months. No cloud spend above $500/month."
[Add your constraint here]
```

Attendees encode their own organizational context. This is the first concrete demonstration that agent behavior is controlled through context, not code changes.

**2. Councillor system prompt** (tag: `councillor_system_prompt`)

`_build_system_prompt()` is pre-scaffolded — it calls `_load_skills()` and has `skills` available as a variable. The fill-in: write the persona and instructions. Attendees decide how aggressive the reviewer is, what tone it takes, what it's an expert in. The `_BASE_INSTRUCTIONS` constant (output schema, verdict definitions) is pre-written so the JSON contract is enforced regardless of what persona they write.

**3. Skill loader** (tag: `councillor_skill_loader`)

`_load_skills()` is pre-scaffolded with the return type `str`. The implement: read all `.md` files from `_SKILLS_DIR`, concatenate, return as a single string. `_SKILLS_DIR` is a visible constant pointing to `council/skills/`. Three files are there.

**4. Output validator** (tag: `councillor_output_validator`)

`_validate_output(data: dict) -> bool` is pre-scaffolded. The implement: check that both `idea_1` and `idea_2` are present, each has `budget`, `values`, `feasibility` keys, each of those has `verdict` (one of PASS/FLAG/KILL) and `reason`. Return False on any structural problem.

### What the Code Teaches

- How to call a model with a system prompt and get structured output back
- What `stop_reason` means and why you check it before using a response
- How one agent's output becomes the next agent's input — explicitly, with no shared memory
- Why enforcing an output contract at the boundary matters (the validator catches bad output before the Coordinator ever sees it)
- The difference between agents that are tools vs. agents that are perspectives

### Key Discussion Moment: Why Multi-Agent at All?

Walk through all five reasons:
1. **Incompatible contexts** — the Budget perspective cannot fully hold the Values perspective without losing its grounding. Good ideas live in the negotiation between them.
2. **Compute parallelism** — in a rate-limit-free world, the three perspectives run simultaneously. Multi-agent is also a compute architecture.
3. **Divide and conquer** — Generator doesn't evaluate; Councillor doesn't pitch. Specialization makes each agent better at its job.
4. **Different task requirements** — creativity (high temperature) and rigor (structured output) need different configurations. You can't set one temperature for both.
5. **The litmus test** — did the agents produce something neither could have alone? If yes, you needed multiple agents. If no, you needed a tool.

**Stretch:** add a 4th skill file perspective of the attendee's choice.

---

## Session 2 — Best Practices

**Duration:** 1 hour  
**Focus:** How do you build a multi-agent system that doesn't fall apart?

### What Attendees Build

**1. Input validator prompt** (tag: `coordinator_input_validator`)

`validate_input()` is fully scaffolded — the `_call()`, JSON parsing, and RouteSignal construction are pre-built. The fill-in: `system_prompt = ""` is the default; attendees write the prompt that tells the model what makes a theme valid vs. gibberish. Should return `{valid: bool, reason: str}`.

**2. Aggregation prompt** (tag: `coordinator_aggregation`)

`route()` is scaffolded — verdict summary building, the `_call()`, and all downstream parsing/routing are pre-built. The fill-in: the system prompt that tells the model how to reason over verdicts. Should it count signals? Weigh reasons? How does it handle the final round? This is the highest-judgment fill-in in the workshop.

**3. Output parser** (tag: `coordinator_output_parser`)

Inside `route()`, after the model call. `action`, `winner_id`, `directive` are pre-declared with safe defaults (`"surface_best"`, `None`, `None`). The implement: extract `action`, `winner_id`, `directive` from the parsed JSON dict using `data.get()`.

**4. Routing logic** (tag: `coordinator_routing`)

Inside `route()`, after parsing. `winner = None` is pre-declared. The implement: look up `winner_id` in the results list, fall back to the highest-scoring idea if not found, return `(RouteSignal(...), tokens)`. A fallback return is pre-written after the solution block.

**5. Token budget** (tag: `coordinator_token_budget`)

`check_token_budget()` is pre-scaffolded. The implement: raise `BudgetExceeded` if `tokens_used + estimated_cost > token_budget`. `BudgetExceeded` is defined in the same file. A bare `return` after the solution block is the no-op fallback.

### What the Code Teaches

- How to enforce input validity before entering an expensive loop
- How to parse structured model output defensively (safe defaults, graceful fallback)
- Why directed re-generation is better than blind retry (the directive carries the failure reason)
- Token budgeting as a first-class concern, not an afterthought
- Circuit breakers: max 2 rounds, enforced in `loop.py` independently of model output

### Key Discussion Moments

**The transcript insight:**
> "The final pitch is the deliverable. But the debate transcript is the insight. The system sometimes won't produce a surviving idea. That's not failure — reading the argument teaches you something about your own constraints you hadn't articulated before."

**Centralized vs. decentralized aggregation:**
> "Should the Councillor weight its own verdicts — 'my budget verdict should count double because budget is existential for us' — or should the Coordinator aggregate all verdicts blindly with equal weight?"

The `aggregate_verdicts()` method (pre-built, hardcoded majority-rules) and the model-based `route()` are both visible in `coordinator.py`. Attendees can read both, discuss the tradeoff, and optionally implement their own version.

**Stretch:** modify the aggregation prompt to weight perspectives differently (e.g., any KILL from budget is an automatic elimination regardless of other verdicts).

---

## Repo Structure

```
the-council/
│
├── main.py                        # CLI entrypoint: python main.py --theme "..."
├── requirements.txt               # google-genai, rich, python-dotenv
├── .env.example                   # GEMINI_API_KEY=
│
├── council/
│   ├── models.py                  # dataclasses: Verdict, IdeaResult, RouteSignal, CouncilSession
│   ├── loop.py                    # main agentic loop — fully pre-built
│   ├── trace.py                   # rich CLI output — fully pre-built
│   │
│   ├── agents/
│   │   ├── base.py                # BaseAgent: Gemini client, _call(), 4s rate-limit sleep
│   │   ├── coordinator.py         # session-2 TODOs + pre-built scaffolding
│   │   ├── councillor.py          # session-1 TODOs + pre-built scaffolding
│   │   ├── generator.py           # pre-built
│   │   └── pitch_writer.py        # pre-built
│   │
│   └── skills/
│       ├── budget.md              # fill-in: YOUR BUDGET CONSTRAINT
│       ├── values.md              # fill-in: YOUR VALUES CONSTRAINT
│       └── feasibility.md         # fill-in: YOUR FEASIBILITY CONSTRAINT
│
└── scripts/
    └── branch.py                  # strips solution blocks → generates session-1 / session-2 branches
```

---

## Branch Strategy

`main` contains the full working solution. Every attendee-facing block is wrapped in tagged comments:

```python
# ##SOLUTION_START: tag_name##
... solution code ...
# ##SOLUTION_END: tag_name##
fallback_placeholder  # syntactically valid, runs when solution is stripped
```

`scripts/branch.py` strips solution blocks and inserts typed TODO comments with hints:

```
python scripts/branch.py --target session-1   # strips councillor TODOs only
python scripts/branch.py --target session-2   # strips all TODOs
```

Session branches are generated from `main`. The workshop should always be run from the appropriate session branch, never from `main`.

### TODO Map

| Tag | Type | File | Session |
|---|---|---|---|
| `councillor_skill_loader` | implement | `councillor.py` | 1 |
| `councillor_system_prompt` | fill-in | `councillor.py` | 1 |
| `councillor_output_validator` | implement | `councillor.py` | 1 |
| `coordinator_input_validator` | fill-in | `coordinator.py` | 2 |
| `coordinator_aggregation` | fill-in | `coordinator.py` | 2 |
| `coordinator_output_parser` | implement | `coordinator.py` | 2 |
| `coordinator_routing` | implement | `coordinator.py` | 2 |
| `coordinator_token_budget` | implement | `coordinator.py` | 2 |
| `skills/budget.md` | fill-in | skills | 1 |
| `skills/values.md` | fill-in | skills | 1 |
| `skills/feasibility.md` | fill-in | skills | 1 |

**Fill-in** = judgment-based (prompts, personas, instructions — what the agent should think)  
**Implement** = code-based (well-scoped logic with obvious inputs/outputs visible in surrounding code)

---

## Trace Output

Every run produces a color-coded terminal trace using `rich`:

- **White panels** — idea text (one per idea per round)
- **White verdict tables** — per-idea, per-perspective: perspective name / PASS·FLAG·KILL (green·yellow·red) / one-sentence reason / score out of 6
- **Blue summary panel** — routing decision with winner/eliminated labels and score, tokens used this round
- **Green pitch panel** — full pitch from Pitch Writer
- **Cyan session panel** — total tokens used vs. budget

Sessions are saved as JSON to `sessions/` (gitignored).

---

## Quickstart

```bash
cd the-council
pip install -r requirements.txt
cp .env.example .env
# add GEMINI_API_KEY to .env

python main.py --theme "tools for remote teams"
```

You're ready if you see round panels, color-coded verdicts, and either a pitch or "No viable idea found."
