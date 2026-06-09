import argparse
import subprocess
import sys


def _preflight_ollama() -> None:
    try:
        subprocess.run(["ollama", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("ERROR: ollama is not installed or not in PATH", file=sys.stderr)
        sys.exit(1)

    from council.agents.base_ollama import MODEL
    result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
    if MODEL not in result.stdout:
        print(f"Pulling {MODEL}...")
        subprocess.run(["ollama", "pull", MODEL], check=True)
    else:
        print(f"Model {MODEL} ready.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="The Council — multi-agent idea evaluation system"
    )
    parser.add_argument("--theme", required=True, help="The idea theme to evaluate")
    parser.add_argument(
        "--provider",
        choices=["gemini", "ollama"],
        default="gemini",
        help="Inference provider (default: gemini)",
    )
    args = parser.parse_args()

    if args.provider == "ollama":
        _preflight_ollama()
        import council.agents.base as _base_mod
        from council.agents.base_ollama import BaseAgent as OllamaBaseAgent
        _base_mod.BaseAgent = OllamaBaseAgent

    from council.loop import run
    run(args.theme)


if __name__ == "__main__":
    main()
