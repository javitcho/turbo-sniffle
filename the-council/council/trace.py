from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from .models import IdeaResult, RouteSignal

console = Console()

_VERDICT_COLORS = {"PASS": "green", "FLAG": "yellow", "KILL": "red"}


def show_round_start(round_number: int, theme: str) -> None:
    console.print(Panel(
        f"[bold]Theme:[/bold] {theme}",
        title=f"[bold cyan]Round {round_number}[/bold cyan]",
        border_style="cyan",
    ))


def show_ideas(ideas: dict[str, str]) -> None:
    for idea_id, text in ideas.items():
        console.print(Panel(
            text,
            title=f"[bold]{idea_id.upper()}[/bold]",
            border_style="white",
        ))


def show_verdicts(results: list[IdeaResult]) -> None:
    for result in results:
        table = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
        table.add_column("Perspective", style="bold", width=14)
        table.add_column("Verdict", width=8)
        table.add_column("Reason")

        for v in result.verdicts:
            # ── QUESTION 1: Where does a KILL verdict become a red panel? Trace it back to the Verdict dataclass in models.py.
            #    (Add your answer as a comment below this line)
            color = _VERDICT_COLORS.get(v.signal, "white")
            table.add_row(
                v.perspective,
                f"[{color}]{v.signal}[/{color}]",
                v.reason,
            )

        console.print(Panel(
            table,
            title=f"[bold]{result.idea_id.upper()}[/bold] — score: {result.score}/6",
            border_style="white",
        ))


# ── QUESTION 2: What would you add to this trace to make a production system debuggable?
#    Think: what information is missing that you'd want when something goes wrong at 2am.
#    (Add your answer as a comment below this line)
def show_round_summary(
    round_number: int,
    signal: RouteSignal,
    tokens_used: int,
    all_results: list[IdeaResult],
) -> None:
    action_display = {
        "advance": "[green]ADVANCE → Pitch Writer[/green]",
        "regenerate": "[yellow]REGENERATE → back to Generator[/yellow]",
        "surface_best": "[yellow]SURFACE BEST (max rounds reached)[/yellow]",
        "reject_input": "[red]REJECTED — invalid input[/red]",
    }.get(signal.action, signal.action)

    lines = [f"Routing: {action_display}"]

    if signal.winner:
        lines.append(f"  [green]✓ {signal.winner.idea_id.upper()} advances (score {signal.winner.score}/6)[/green]")
    eliminated = [r for r in all_results if signal.winner is None or r.idea_id != signal.winner.idea_id]
    for r in eliminated:
        lines.append(f"  [red]✗ {r.idea_id.upper()} eliminated (score {r.score}/6)[/red]")

    lines.append(f"Tokens this round: {tokens_used}")

    if signal.directive and signal.action == "regenerate":
        lines.append(f"\nDirective: {signal.directive}")

    console.print(Panel(
        "\n".join(lines),
        title=f"[bold blue]Round {round_number} Summary[/bold blue]",
        border_style="blue",
    ))


def show_rejection(reason: str) -> None:
    console.print(Panel(
        f"[red]{reason}[/red]",
        title="[bold red]Input Rejected[/bold red]",
        border_style="red",
    ))


def show_pitch(pitch: str, winner: IdeaResult) -> None:
    console.print(Panel(
        pitch,
        title=f"[bold green]Pitch — {winner.idea_id.upper()}[/bold green]",
        border_style="green",
    ))


def show_no_winner() -> None:
    console.print(Panel(
        "[red]No viable idea found after all rounds. Review the transcript above for insights.[/red]",
        title="[bold red]No Viable Idea[/bold red]",
        border_style="red",
    ))


# ── QUESTION 3: This is our mini LangFuse. What does the real LangFuse add that this doesn't?
#    (Hint: persistence, search, cost tracking, latency per agent)
#    (Add your answer as a comment below this line)
def show_session_total(total_tokens: int, budget: int) -> None:
    color = "green" if total_tokens < budget * 0.8 else "yellow"
    console.print(Panel(
        f"[{color}]Total tokens used: {total_tokens} / {budget}[/{color}]",
        title="[bold]Session Complete[/bold]",
        border_style="cyan",
    ))
