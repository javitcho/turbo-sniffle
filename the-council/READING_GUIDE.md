# Reading Guide

## loop.py — Session 1

Open `council/loop.py`. Find the 5 QUESTION comments and answer each one directly in the file as a code comment below the question line.

You have **5 minutes solo**, then we discuss together.

Key things to look for:
- How data moves from one agent to the next (look at function call arguments)
- Where the loop starts, continues, and stops (search for `for`, `break`, `return`, `else`)
- What gets checked on every API response before the result is used
- Where state lives and who is allowed to change it

---

## trace.py — Session 2

Open `council/trace.py`. Find the 3 QUESTION comments and answer each one directly in the file as a code comment below the question line.

You have **3 minutes solo**, then we discuss.

Key things to look for:
- How a Verdict signal (`PASS` / `FLAG` / `KILL`) maps to a color — follow it from `models.py` to the terminal
- What data is available at render time vs. what is missing
- What the difference is between a trace that helps you demo and one that helps you debug
