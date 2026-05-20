import argparse
import sys
from council.loop import run


def main() -> None:
    parser = argparse.ArgumentParser(
        description="The Council — multi-agent idea evaluation system"
    )
    parser.add_argument("--theme", required=True, help="The idea theme to evaluate")
    args = parser.parse_args()

    run(args.theme)


if __name__ == "__main__":
    main()
