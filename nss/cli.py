"""NSS CLI — AWS Network & Security Solutions."""

import click
from rich.console import Console
from rich.table import Table

from nss.clients import client
from nss.config import BUNDLES, get_client, load_clients
from nss.services import ALL_SERVICES, SERVICE_MAP

console = Console()


@click.group()
@click.version_option(package_name="nss")
def main():
    """NSS — Deploy and manage network & security services on AWS.

    \b
    Quick start:
      nss client add acme --account-id 123456789012 --vpc-id vpc-abc123
      nss deploy all acme --bundle starter
      nss status all acme
      nss cost acme
    """


main.add_command(client)


# --- Deploy ---

@main.group()
def deploy():
    """Deploy security services for a client."""


@deploy.command("all")
@click.argument("client_name")
@click.option("--bundle", type=click.Choice(["starter", "professional", "enterprise"]), default="starter",
              help="Service bundle to deploy (default: starter)")
def deploy_all(client_name, bundle):
    """Deploy a full bundle of services."""
    get_client(client_name)  # validate client exists
    services = BUNDLES[bundle]
    console.print(f"\n[bold]Deploying '{bundle}' bundle for {client_name}[/bold]")
    console.print(f"Services: {', '.join(services)}\n")

    for svc_name in services:
        try:
            svc_cls = SERVICE_MAP[svc_name]
            svc = svc_cls(client_name)
            svc.deploy()
            console.print()
        except Exception as e:
            console.print(f"[red]Failed to deploy {svc_name}: {e}[/red]\n")

    console.print(f"[bold green]Bundle '{bundle}' deployment complete for {client_name}.[/bold green]")


# Individual service deploy commands
for _svc_name in ALL_SERVICES:
    _svc_slug = _svc_name  # capture in closure

    def _make_deploy_cmd(slug):
        @deploy.command(slug)
        @click.argument("client_name")
        def _cmd(client_name, _slug=slug):
            """Deploy this service."""
            get_client(client_name)
            svc = SERVICE_MAP[_slug](client_name)
            svc.deploy()
        _cmd.__doc__ = f"Deploy {slug} for a client."
        return _cmd

    _make_deploy_cmd(_svc_slug)


# --- Status ---

@main.group()
def status():
    """Check status of deployed services."""


@status.command("all")
@click.argument("client_name")
def status_all(client_name):
    """Show status of all services for a client."""
    get_client(client_name)

    table = Table(title=f"Service Status — {client_name}")
    table.add_column("Service", style="bold")
    table.add_column("Status")
    table.add_column("Details")

    for svc_name in ALL_SERVICES:
        try:
            svc = SERVICE_MAP[svc_name](client_name)
            info = svc.status()
            st = info.pop("status", "unknown")
            color = "green" if st == "active" else "yellow" if st == "not deployed" else "red"
            details = ", ".join(f"{k}={v}" for k, v in info.items()) if info else ""
            table.add_row(svc_name, f"[{color}]{st}[/{color}]", details[:80])
        except Exception as e:
            table.add_row(svc_name, "[red]error[/red]", str(e)[:80])

    console.print(table)


for _svc_name in ALL_SERVICES:
    _svc_slug = _svc_name

    def _make_status_cmd(slug):
        @status.command(slug)
        @click.argument("client_name")
        def _cmd(client_name, _slug=slug):
            """Check status of this service."""
            get_client(client_name)
            svc = SERVICE_MAP[_slug](client_name)
            info = svc.status()
            console.print(f"\n[bold]{_slug}[/bold] — {client_name}")
            for k, v in info.items():
                console.print(f"  {k}: {v}")
            console.print()
        _cmd.__doc__ = f"Check {slug} status for a client."
        return _cmd

    _make_status_cmd(_svc_slug)


# --- Teardown ---

@main.group()
def teardown():
    """Tear down (remove) deployed services."""


@teardown.command("all")
@click.argument("client_name")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def teardown_all(client_name, yes):
    """Tear down ALL services for a client."""
    get_client(client_name)

    if not yes:
        click.confirm(
            f"This will remove ALL deployed services for '{client_name}'. Continue?",
            abort=True,
        )

    for svc_name in reversed(ALL_SERVICES):
        state = SERVICE_MAP[svc_name](client_name)._get_service_state()
        if state.get("status") == "active":
            try:
                svc = SERVICE_MAP[svc_name](client_name)
                svc.teardown()
                console.print()
            except Exception as e:
                console.print(f"[red]Failed to teardown {svc_name}: {e}[/red]\n")

    console.print(f"[bold green]All services torn down for {client_name}.[/bold green]")


for _svc_name in ALL_SERVICES:
    _svc_slug = _svc_name

    def _make_teardown_cmd(slug):
        @teardown.command(slug)
        @click.argument("client_name")
        @click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
        def _cmd(client_name, yes, _slug=slug):
            """Tear down this service."""
            get_client(client_name)
            if not yes:
                click.confirm(f"Tear down {_slug} for '{client_name}'?", abort=True)
            svc = SERVICE_MAP[_slug](client_name)
            svc.teardown()
        _cmd.__doc__ = f"Tear down {slug} for a client."
        return _cmd

    _make_teardown_cmd(_svc_slug)


# --- Cost ---

@main.command()
@click.argument("client_name")
@click.option("--bundle", type=click.Choice(["starter", "professional", "enterprise", "all"]),
              default="all", help="Estimate for a specific bundle or all services")
def cost(client_name, bundle):
    """Estimate monthly costs and margins for a client."""
    get_client(client_name)

    if bundle == "all":
        services = ALL_SERVICES
    else:
        services = BUNDLES[bundle]

    table = Table(title=f"Cost Estimate — {client_name} ({bundle})")
    table.add_column("Service", style="bold")
    table.add_column("AWS Cost/mo", justify="right")
    table.add_column("Sell Price/mo", justify="right")
    table.add_column("Margin/mo", justify="right", style="green")
    table.add_column("Margin %", justify="right")
    table.add_column("Detail")

    total_cost = 0
    total_sell = 0

    for svc_name in services:
        try:
            svc = SERVICE_MAP[svc_name](client_name)
            est = svc.estimate_cost()
            aws = est["aws_cost"]
            sell = est["sell_price"]
            margin = est["margin"]
            pct = est["margin_pct"]
            total_cost += aws
            total_sell += sell

            pct_color = "green" if pct >= 60 else "yellow" if pct >= 30 else "red"
            table.add_row(
                svc_name,
                f"${aws:,.2f}",
                f"${sell:,.2f}",
                f"${margin:,.2f}",
                f"[{pct_color}]{pct:.0f}%[/{pct_color}]",
                est.get("detail", ""),
            )
        except Exception as e:
            table.add_row(svc_name, "—", "—", "—", "—", f"error: {e}")

    total_margin = total_sell - total_cost
    total_pct = round((1 - total_cost / total_sell) * 100, 1) if total_sell else 0
    table.add_section()
    table.add_row(
        "[bold]TOTAL[/bold]",
        f"[bold]${total_cost:,.2f}[/bold]",
        f"[bold]${total_sell:,.2f}[/bold]",
        f"[bold green]${total_margin:,.2f}[/bold green]",
        f"[bold]{total_pct:.0f}%[/bold]",
        "",
    )

    console.print(table)
    console.print(f"\n  Annual revenue: [bold]${total_sell * 12:,.0f}[/bold]")
    console.print(f"  Annual margin:  [bold green]${total_margin * 12:,.0f}[/bold green]")
    console.print()


# --- Info ---

@main.command()
def services():
    """List all available services."""
    table = Table(title="Available Services")
    table.add_column("Service", style="bold")
    table.add_column("Description")
    table.add_column("AWS Services Used")

    for name, cls in SERVICE_MAP.items():
        table.add_row(name, cls.description, ", ".join(cls.aws_services_used))

    console.print(table)

    console.print("\n[bold]Bundles:[/bold]")
    for bundle_name, svc_list in BUNDLES.items():
        console.print(f"  {bundle_name}: {', '.join(svc_list)}")
    console.print()


if __name__ == "__main__":
    main()
