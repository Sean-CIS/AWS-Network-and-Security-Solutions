"""Client management commands."""

import click
from rich.console import Console
from rich.table import Table

from nss.config import load_clients, save_clients

console = Console()


@click.group()
def client():
    """Manage clients."""


@client.command()
@click.argument("name")
@click.option("--account-id", required=True, help="AWS account ID")
@click.option("--region", default="us-east-1", help="AWS region (default: us-east-1)")
@click.option("--vpc-id", default=None, help="VPC ID to protect")
@click.option("--users", default=25, type=int, help="Number of users (for cost estimates)")
@click.option("--endpoints", default=10, type=int, help="Number of endpoints (for EDR)")
@click.option("--servers", default=5, type=int, help="Number of servers (for backup/DR)")
@click.option("--data-gb", default=500, type=int, help="Estimated data in GB (for backup)")
def add(name, account_id, region, vpc_id, users, endpoints, servers, data_gb):
    """Add a new client."""
    clients = load_clients()
    if name in clients:
        raise click.ClickException(f"Client '{name}' already exists.")

    clients[name] = {
        "account_id": account_id,
        "region": region,
        "vpc_id": vpc_id,
        "users": users,
        "endpoints": endpoints,
        "servers": servers,
        "data_gb": data_gb,
        "services": {},
    }
    save_clients(clients)
    console.print(f"[green]Client '{name}' added.[/green]")


@client.command("list")
def list_clients():
    """List all clients."""
    clients = load_clients()
    if not clients:
        console.print("[yellow]No clients yet. Run: nss client add <name> --account-id <id>[/yellow]")
        return

    table = Table(title="Clients")
    table.add_column("Name", style="bold")
    table.add_column("Account ID")
    table.add_column("Region")
    table.add_column("Users")
    table.add_column("Active Services")

    for name, data in clients.items():
        active = [s for s, info in data.get("services", {}).items() if info.get("status") == "active"]
        table.add_row(name, data["account_id"], data["region"], str(data["users"]), str(len(active)))

    console.print(table)


@client.command()
@click.argument("name")
def show(name):
    """Show details for a client."""
    clients = load_clients()
    if name not in clients:
        raise click.ClickException(f"Client '{name}' not found.")

    data = clients[name]
    console.print(f"\n[bold]{name}[/bold]")
    console.print(f"  Account ID:  {data['account_id']}")
    console.print(f"  Region:      {data['region']}")
    console.print(f"  VPC:         {data.get('vpc_id', 'not set')}")
    console.print(f"  Users:       {data['users']}")
    console.print(f"  Endpoints:   {data['endpoints']}")
    console.print(f"  Servers:     {data['servers']}")
    console.print(f"  Data (GB):   {data['data_gb']}")

    services = data.get("services", {})
    if services:
        console.print("\n  [bold]Services:[/bold]")
        for svc, info in services.items():
            status = info.get("status", "unknown")
            color = "green" if status == "active" else "yellow" if status == "deploying" else "red"
            console.print(f"    {svc}: [{color}]{status}[/{color}]")
    else:
        console.print("\n  [yellow]No services deployed.[/yellow]")
    console.print()


@client.command()
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def remove(name, yes):
    """Remove a client."""
    clients = load_clients()
    if name not in clients:
        raise click.ClickException(f"Client '{name}' not found.")

    active = [s for s, info in clients[name].get("services", {}).items() if info.get("status") == "active"]
    if active and not yes:
        click.confirm(
            f"Client '{name}' has {len(active)} active service(s). Remove anyway?",
            abort=True,
        )

    del clients[name]
    save_clients(clients)
    console.print(f"[green]Client '{name}' removed.[/green]")
