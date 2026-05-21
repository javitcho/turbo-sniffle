"""
Generate session branches by stripping SOLUTION_START/SOLUTION_END blocks.

Usage:
    python scripts/branch.py --target session-1
    python scripts/branch.py --target session-2
"""
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent

SESSION_TODO_TAGS = {
    "session-1": {
        "councillor_skill_loader",
        "councillor_system_prompt",
        "councillor_output_validator",
    },
    "session-2": {
        "councillor_skill_loader",
        "councillor_system_prompt",
        "councillor_output_validator",
        "coordinator_input_validator",
        "coordinator_output_parser",
        "coordinator_aggregation",
        "coordinator_routing",
        "coordinator_token_budget",
    },
}

# Per-tag TODO text emitted into the session branch in place of the solution block.
# The source file already contains the fallback placeholder (return "", return True, etc.)
# after the solution block, so the branch script only needs to insert the TODO comment.
TODO_CONFIG = {
    "councillor_skill_loader": {
        "type": "implement",
        "text": (
            "Read each file in _SKILLS_DIR, concatenate their contents, "
            "and return as a single string."
        ),
        "hint": (
            "_SKILLS_DIR points to council/skills/ — "
            "it contains budget.md, values.md, feasibility.md."
        ),
    },
    "councillor_system_prompt": {
        "type": "fill-in",
        "text": (
            "Write your Councillor's persona and instructions. "
            "What perspective does it bring? What output format does it enforce? "
            "Look at the skill files for context."
        ),
    },
    "councillor_output_validator": {
        "type": "implement",
        "text": (
            "Check that the JSON contains an entry for each idea, and each entry "
            "has 'budget', 'values', and 'feasibility' keys, each with 'verdict' and 'reason'."
        ),
        "hint": "Valid verdicts are PASS, FLAG, KILL. Return False on any structural problem.",
    },
    "coordinator_input_validator": {
        "type": "fill-in",
        "text": (
            "Write the prompt that asks the model to decide if the theme is a valid "
            "product idea space. Should return JSON: {valid: bool, reason: str}."
        ),
    },
    "coordinator_aggregation": {
        "type": "fill-in",
        "text": (
            "Write the prompt that reasons over all Councillor verdicts and decides what to do. "
            "Pass it the ideas, their per-perspective verdicts with reasons, and the current round number."
        ),
    },
    "coordinator_output_parser": {
        "type": "implement",
        "text": "Parse the coordinator's JSON response into action, winner_id, and directive.",
        "hint": (
            "Use data.get() with safe defaults. "
            "action, winner_id, and directive are already declared above with fallback values."
        ),
    },
    "coordinator_routing": {
        "type": "implement",
        "text": (
            "Look up the winner IdeaResult by winner_id and return a RouteSignal. "
            "Fall back to the highest-scoring idea if winner_id is missing."
        ),
        "hint": (
            "Valid actions: 'advance', 'regenerate', 'surface_best'. "
            "winner_id is a string like 'idea_1' — find it in the results list."
        ),
    },
    "coordinator_token_budget": {
        "type": "implement",
        "text": "Raise BudgetExceeded if tokens_used + estimated_cost would exceed token_budget.",
        "hint": "BudgetExceeded is defined in this file. The 'return' below is the no-op fallback.",
    },
}

_START_RE = re.compile(r"# ##SOLUTION_START: (\w+)##")
_END_RE = re.compile(r"# ##SOLUTION_END: (\w+)##")


def _todo_lines(tag: str, indent: str) -> list[str]:
    config = TODO_CONFIG.get(tag, {})
    todo_type = config.get("type", "implement")
    text = config.get("text", f"Implement {tag}.")
    hint = config.get("hint", "")

    prefix = "fill in" if todo_type == "fill-in" else "implement"
    lines = [f"{indent}# TODO ({prefix}): {text}\n"]
    if hint:
        lines.append(f"{indent}# Hint: {hint}\n")
    return lines


def strip_solutions(source: str, tags_to_strip: set[str]) -> str:
    lines = source.splitlines(keepends=True)
    output = []
    in_block = False
    current_tag = None

    for line in lines:
        start_match = _START_RE.search(line)
        end_match = _END_RE.search(line)

        if start_match:
            tag = start_match.group(1)
            if tag in tags_to_strip:
                in_block = True
                current_tag = tag
                indent = " " * (len(line) - len(line.lstrip()))
                output.extend(_todo_lines(tag, indent))
                continue

        if end_match and in_block and end_match.group(1) == current_tag:
            in_block = False
            current_tag = None
            continue

        if not in_block:
            output.append(line)

    return "".join(output)


def run_git(args: list[str]) -> str:
    result = subprocess.run(
        ["git"] + args,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Generate workshop session branches")
    parser.add_argument("--target", choices=["session-1", "session-2"], required=True)
    args = parser.parse_args()

    target = args.target
    tags_to_strip = SESSION_TODO_TAGS[target]

    current_branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    if current_branch != "main":
        print(f"ERROR: must be on main branch, currently on {current_branch}")
        sys.exit(1)

    try:
        run_git(["branch", "-D", target])
    except subprocess.CalledProcessError:
        pass

    run_git(["checkout", "-b", target])

    py_files = list(REPO_ROOT.glob("**/*.py"))
    modified = []

    for path in py_files:
        original = path.read_text()
        stripped = strip_solutions(original, tags_to_strip)
        if stripped != original:
            path.write_text(stripped)
            modified.append(str(path.relative_to(REPO_ROOT)))

    if modified:
        run_git(["add"] + modified)
        run_git(["commit", "-m", f"Generate {target} workshop branch (TODOs stripped)"])
        print(f"Created branch '{target}' with {len(modified)} file(s) modified:")
        for f in modified:
            print(f"  {f}")
    else:
        print(f"No files modified for {target}.")

    run_git(["checkout", "main"])
    print(f"\nBack on main. Branch '{target}' is ready.")


if __name__ == "__main__":
    main()
