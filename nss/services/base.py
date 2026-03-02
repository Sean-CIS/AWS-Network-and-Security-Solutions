"""Base class for all security services."""

import json
from abc import ABC, abstractmethod

import boto3
from rich.console import Console

from nss.config import load_clients, save_clients

console = Console()


class BaseService(ABC):
    """Base class every service module inherits from."""

    name: str = ""
    aws_services_used: list[str] = []
    description: str = ""

    def __init__(self, client_name: str):
        self.client_name = client_name
        clients = load_clients()
        if client_name not in clients:
            raise RuntimeError(f"Client '{client_name}' not found.")
        self.client_data = clients[client_name]
        self.region = self.client_data["region"]
        self.account_id = self.client_data["account_id"]
        self.vpc_id = self.client_data.get("vpc_id")

    def _session(self) -> boto3.Session:
        return boto3.Session(region_name=self.region)

    def _boto(self, service: str):
        return self._session().client(service)

    def _tag(self, extra: dict | None = None) -> list[dict]:
        tags = [
            {"Key": "ManagedBy", "Value": "nss"},
            {"Key": "NssClient", "Value": self.client_name},
            {"Key": "NssService", "Value": self.name},
        ]
        if extra:
            tags.extend({"Key": k, "Value": v} for k, v in extra.items())
        return tags

    def _tag_dict(self, extra: dict | None = None) -> dict:
        d = {"ManagedBy": "nss", "NssClient": self.client_name, "NssService": self.name}
        if extra:
            d.update(extra)
        return d

    def _save_service_state(self, status: str, resources: dict | None = None):
        clients = load_clients()
        svc_data = clients[self.client_name].setdefault("services", {}).setdefault(self.name, {})
        svc_data["status"] = status
        if resources is not None:
            svc_data["resources"] = resources
        save_clients(clients)

    def _get_service_state(self) -> dict:
        clients = load_clients()
        return clients[self.client_name].get("services", {}).get(self.name, {})

    @abstractmethod
    def deploy(self) -> dict:
        """Deploy the service. Returns dict of created resource IDs."""

    @abstractmethod
    def status(self) -> dict:
        """Check live status of the service. Returns status info."""

    @abstractmethod
    def teardown(self) -> bool:
        """Remove all resources for this service. Returns True on success."""

    @abstractmethod
    def estimate_cost(self) -> dict:
        """Estimate monthly cost. Returns {'aws_cost': float, 'sell_price': float, 'margin': float}."""
