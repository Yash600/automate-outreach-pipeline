from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

def log_stage(num: int, tool: str, message: str):
    console.print(f"\n[bold cyan]Stage {num} — {tool}[/bold cyan]")
    console.print(f"  [dim]{message}[/dim]")

def log_success(message: str):
    console.print(f"  [bold green]✓[/bold green] {message}")

def log_error(message: str):
    console.print(f"  [bold red]✗[/bold red] {message}")

def log_warning(message: str):
    console.print(f"  [bold yellow]⚠[/bold yellow] {message}")

def log_info(message: str):
    console.print(f"  [dim]→[/dim] {message}")

def log_checkpoint(contacts: list):
    console.print("\n")
    console.print(Panel("[bold yellow]⚠  SAFETY CHECKPOINT[/bold yellow]\nReview contacts below before emails are sent.", expand=False))

    table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Name", min_width=18)
    table.add_column("Title", min_width=20)
    table.add_column("Company", min_width=16)
    table.add_column("Email", min_width=24)

    for i, c in enumerate(contacts, 1):
        table.add_row(
            str(i),
            c.get("name", "—"),
            c.get("title", "—"),
            c.get("company", "—"),
            c.get("email", "—"),
        )

    console.print(table)
    console.print(f"\n  [bold]{len(contacts)} contacts[/bold] ready to receive outreach.")
