# The Council

A multi-agent idea evaluation system built with the Gemini API. You bring a theme. The Council generates ideas, evaluates each one from three adversarial perspectives — budget, values, and feasibility — and either advances a survivor to a written pitch or loops back with a directive explaining what failed.

The interesting output isn't always the pitch. It's the debate transcript.

---

## Setup

```bash
cd the-council
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY to .env
```

Get a free API key at [aistudio.google.com](https://aistudio.google.com).

## Run

```bash
python main.py --theme "tools for remote teams"
```

You're ready when you see round panels, color-coded verdicts (green PASS / yellow FLAG / red KILL), and either a pitch or "No viable idea found."

---

## Before You Run: Fill In Your Constraints

The Council evaluates ideas against *your* context, not generic best practices. Open the skill files and fill in the marked sections:

- `council/skills/budget.md` — your budget, team size, timeline
- `council/skills/values.md` — what your org won't compromise on
- `council/skills/feasibility.md` — your stack, known limitations

Specific constraints produce sharp verdicts. Vague ones produce mush.

---

## How It Works

```
User prompt (theme)
        │
        ▼
   Coordinator ── validates input
        │
        └── valid ──► Generator ──► [idea_1, idea_2]
                                           │
                                           ▼
                                      Councillor
                                  (budget / values / feasibility)
                                           │
                                           ▼
                                      Coordinator ── aggregates + routes
                                           │
                                           ├── survivor found ──► Pitch Writer ──► done
                                           │
                                           └── all killed ──► Generator (with directive)
                                                              max 2 rounds
```

**Agents:**

| Agent | Role |
|---|---|
| Coordinator | Validates input, builds routing prompt, decides what happens next |
| Generator | Produces 2 ideas per round, shaped by any failure directive |
| Councillor | Evaluates both ideas across all three perspectives in one call |
| Pitch Writer | Turns the surviving idea into a structured one-pager |

All communication is explicit — no shared state, no globals. Each agent's output is the next agent's input.

---

## Workshop Branches

This repo is designed as a workshop skeleton. `main` is the full solution. Session branches have the implementation replaced with typed TODOs for attendees to fill in.

| Branch | What attendees build |
|---|---|
| `main` | Full working solution — never hand this to attendees |
| `session-1` | Councillor: skill loader, system prompt, output validator |
| `session-2` | Session-1 complete + Coordinator: input validator, aggregation prompt, output parser, routing, token budget |

To regenerate branches after editing `main`:

```bash
python scripts/branch.py --target session-1
python scripts/branch.py --target session-2
```

---

## Stack

- **Model:** `gemini-3.1-flash-lite` via `google-genai` (official SDK)
- **Output:** `rich` — color-coded terminal panels
- **Config:** `python-dotenv`
- **JSON mode:** all model calls use `response_mime_type="application/json"` — no free-text parsing
