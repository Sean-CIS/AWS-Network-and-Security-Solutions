"""Configuration and client data management."""

import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".nss"
CLIENTS_FILE = CONFIG_DIR / "clients.json"

BUNDLES = {
    "starter": [
        "dns-filtering",
        "ddos-protection",
        "monitoring",
        "backup",
        "vuln-scanning",
    ],
    "professional": [
        "dns-filtering",
        "ddos-protection",
        "monitoring",
        "backup",
        "vuln-scanning",
        "siem",
        "ids-ips",
        "firewall",
        "edr",
        "email-security",
    ],
    "enterprise": [
        "dns-filtering",
        "ddos-protection",
        "monitoring",
        "backup",
        "vuln-scanning",
        "siem",
        "ids-ips",
        "firewall",
        "edr",
        "email-security",
        "compliance",
        "vpn",
    ],
}


def ensure_config_dir():
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if not CLIENTS_FILE.exists():
        CLIENTS_FILE.write_text("{}")


def load_clients() -> dict:
    ensure_config_dir()
    return json.loads(CLIENTS_FILE.read_text())


def save_clients(clients: dict):
    ensure_config_dir()
    CLIENTS_FILE.write_text(json.dumps(clients, indent=2))


def get_client(name: str) -> dict:
    clients = load_clients()
    if name not in clients:
        raise click_exception(f"Client '{name}' not found. Run: nss client list")
    return clients[name]


def click_exception(msg: str):
    import click
    return click.ClickException(msg)
