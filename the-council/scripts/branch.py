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

_START_RE = re.compile(r"# ##SOLUTION_START: (\w+)##")
_END_RE = re.compile(r"# ##SOLUTION_END: (\w+)##")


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
                indent = len(line) - len(line.lstrip())
                output.append(" " * indent + f"# TODO: {tag}\n")
                output.append(" " * indent + "pass\n")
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

    # Ensure we're on main
    current_branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    if current_branch != "main":
        print(f"ERROR: must be on main branch, currently on {current_branch}")
        sys.exit(1)

    # Create or reset the target branch
    try:
        run_git(["branch", "-D", target])
    except subprocess.CalledProcessError:
        pass  # branch didn't exist yet

    run_git(["checkout", "-b", target])

    # Process Python files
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

    # Return to main
    run_git(["checkout", "main"])
    print(f"\nBack on main. Branch '{target}' is ready.")


if __name__ == "__main__":
    main()
