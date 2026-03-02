"""Compliance Monitoring — Security Hub + AWS Config + Audit Manager."""

from nss.services.base import BaseService, console


STANDARDS = {
    "cis": "arn:aws:securityhub:::ruleset/cis-aws-foundations-benchmark/v/1.4.0",
    "pci": "arn:aws:securityhub:::ruleset/pci-dss/v/3.2.1",
    "foundational": "arn:aws:securityhub:::standards/aws-foundational-security-best-practices/v/1.0.0",
}


class ComplianceService(BaseService):
    name = "compliance"
    aws_services_used = ["securityhub", "config", "auditmanager"]
    description = "Compliance monitoring via Security Hub, Config, and Audit Manager"

    def deploy(self) -> dict:
        console.print(f"[bold]Deploying Compliance Monitoring for {self.client_name}...[/bold]")
        resources = {}

        # 1. Enable AWS Config
        config_client = self._boto("config")
        try:
            config_client.put_configuration_recorder(
                ConfigurationRecorder={
                    "name": f"nss-{self.client_name}-recorder",
                    "roleARN": f"arn:aws:iam::{self.account_id}:role/aws-service-role/config.amazonaws.com/AWSServiceRoleForConfig",
                    "recordingGroup": {"allSupported": True, "includeGlobalResourceTypes": True},
                }
            )
            console.print("  AWS Config recorder configured")
            resources["config_recorder"] = f"nss-{self.client_name}-recorder"
        except Exception as e:
            console.print(f"  [yellow]Config recorder: {e}[/yellow]")

        # 2. Enable Security Hub
        sh = self._boto("securityhub")
        try:
            sh.enable_security_hub(
                EnableDefaultStandards=True,
                Tags=self._tag_dict(),
            )
            console.print("  Security Hub enabled with default standards")
            resources["security_hub"] = "enabled"

            # Enable additional standards
            for label, arn in STANDARDS.items():
                try:
                    sh.batch_enable_standards(
                        StandardsSubscriptionRequests=[{"StandardsArn": arn}]
                    )
                    console.print(f"    Enabled standard: {label}")
                except Exception:
                    pass
        except Exception as e:
            console.print(f"  [yellow]Security Hub: {e}[/yellow]")

        # 3. Enable Audit Manager
        audit = self._boto("auditmanager")
        try:
            audit.register_account()
            console.print("  Audit Manager registered")
            resources["audit_manager"] = "enabled"
        except Exception as e:
            console.print(f"  [yellow]Audit Manager: {e}[/yellow]")

        self._save_service_state("active", resources)
        console.print("[green]Compliance Monitoring deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        result = {"status": "active"}

        # Check Security Hub
        sh = self._boto("securityhub")
        try:
            standards = sh.get_enabled_standards()
            result["enabled_standards"] = len(standards.get("StandardsSubscriptions", []))

            # Get compliance score
            findings = sh.get_findings(
                Filters={"ComplianceStatus": [{"Value": "FAILED", "Comparison": "EQUALS"}]},
                MaxResults=1,
            )
            result["has_failed_findings"] = len(findings.get("Findings", [])) > 0
        except Exception:
            result["security_hub"] = "not reachable"

        # Check Config
        config_client = self._boto("config")
        try:
            recorders = config_client.describe_configuration_recorders()
            result["config_recorders"] = len(recorders.get("ConfigurationRecorders", []))
        except Exception:
            result["config"] = "not reachable"

        return result

    def teardown(self) -> bool:
        console.print(f"[bold]Tearing down Compliance Monitoring for {self.client_name}...[/bold]")

        # Disable Security Hub
        sh = self._boto("securityhub")
        try:
            sh.disable_security_hub()
            console.print("  Disabled Security Hub")
        except Exception as e:
            console.print(f"  [yellow]Security Hub: {e}[/yellow]")

        # Stop Config recorder
        config_client = self._boto("config")
        try:
            config_client.stop_configuration_recorder(
                ConfigurationRecorderName=f"nss-{self.client_name}-recorder"
            )
            config_client.delete_configuration_recorder(
                ConfigurationRecorderName=f"nss-{self.client_name}-recorder"
            )
            console.print("  Deleted Config recorder")
        except Exception as e:
            console.print(f"  [yellow]Config: {e}[/yellow]")

        # Deregister Audit Manager
        audit = self._boto("auditmanager")
        try:
            audit.deregister_account()
            console.print("  Deregistered Audit Manager")
        except Exception as e:
            console.print(f"  [yellow]Audit Manager: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Compliance Monitoring torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        servers = self.client_data["servers"]
        # Security Hub: ~$0.0010/check. Config: ~$0.003/item. Audit Manager: ~$1.25/resource
        config_cost = servers * 50 * 0.003  # 50 config items per server
        sh_cost = servers * 20 * 0.001  # 20 checks per server
        audit_cost = servers * 1.25
        aws_cost = round(config_cost + sh_cost + audit_cost + 10, 2)  # +10 base
        sell_price = 2500.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": f"Security Hub + Config + Audit Manager for {servers} servers",
        }
