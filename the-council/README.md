# The Council

A multi-agent idea evaluation system built with the Gemini API. Ideas are brought before a Council of adversarial perspectives — budget, values, and feasibility — and survive (or don't) through structured scrutiny.

## Setup

```bash
git clone [REPO] && cd the-council
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY to .env
```

## Run

```bash
python main.py --theme "tools for remote teams"
```

You're ready if you see the Council trace output — round panels, color-coded verdicts, and either a pitch or "No viable idea found."

## Workshop Branches

| Branch | Contents |
|---|---|
| `main` | Full solution |
| `session-1` | Councillor TODOs: skill loader, system prompt, output validator |
| `session-2` | Session-1 complete + Coordinator TODOs |

To regenerate branches after editing `main`:

```bash
python scripts/branch.py --target session-1
python scripts/branch.py --target session-2
```

## Architecture

```
User prompt (theme)
        │
        ▼
   Coordinator ──► validates input
                   │
                   └── valid ──► Generator ──► [idea_1, idea_2]
                                                      │
                                                      ▼
                                               Councillor (per idea)
                                               { budget, values, feasibility }
                                                      │
                                                      ▼
                                               Coordinator ──► aggregates + routes
                                                      │
                                                      ├── any PASS? ──► Pitch Writer ──► done
                                                      │
                                                      └── all KILLED? ──► back to Generator
                                                                          (max 2 rounds)
```

## Skill Files

Edit `council/skills/*.md` to encode your context:

- `budget.md` — your budget, team size, timeline
- `values.md` — what your org won't compromise on
- `feasibility.md` — your stack, users, known limitations

## Rate Limits

Built for the Gemini free tier: 5 requests per minute. Each round makes ~4 requests; the system sleeps 12 seconds between calls automatically.
