"""Vulnerability Scanning — Amazon Inspector."""

from nss.services.base import BaseService, console


class VulnScanningService(BaseService):
    name = "vuln-scanning"
    aws_services_used = ["inspector2"]
    description = "Continuous vulnerability scanning via Amazon Inspector"

    def deploy(self) -> dict:
        inspector = self._boto("inspector2")

        console.print(f"[bold]Deploying Vulnerability Scanning for {self.client_name}...[/bold]")

        # Enable Inspector for EC2, ECR, and Lambda
        resp = inspector.enable(
            resourceTypes=["EC2", "ECR", "LAMBDA"],
            accountIds=[self.account_id],
        )

        console.print("  Enabled Amazon Inspector for:")
        console.print("    - EC2 instances")
        console.print("    - ECR container images")
        console.print("    - Lambda functions")

        failed = resp.get("failedAccounts", [])
        if failed:
            for f in failed:
                console.print(f"  [yellow]Warning: {f.get('accountId')} — {f.get('errorMessage')}[/yellow]")

        resources = {"scan_types": ["EC2", "ECR", "LAMBDA"]}
        self._save_service_state("active", resources)
        console.print("[green]Vulnerability Scanning deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        inspector = self._boto("inspector2")

        try:
            batch = inspector.batch_get_account_status(accountIds=[self.account_id])
            accounts = batch.get("accounts", [])
            if not accounts:
                return {"status": "unknown"}

            acct = accounts[0]
            result = {
                "status": "active",
                "ec2_scanning": acct.get("resourceState", {}).get("ec2", {}).get("status", "unknown"),
                "ecr_scanning": acct.get("resourceState", {}).get("ecr", {}).get("status", "unknown"),
                "lambda_scanning": acct.get("resourceState", {}).get("lambda", {}).get("status", "unknown"),
            }

            # Get finding counts
            findings = inspector.list_finding_aggregations(
                aggregationType="ACCOUNT",
            )
            for resp in findings.get("responses", []):
                counts = resp.get("accountAggregation", {}).get("severityCounts", {})
                result["findings_critical"] = counts.get("critical", 0)
                result["findings_high"] = counts.get("high", 0)
                result["findings_medium"] = counts.get("medium", 0)

            return result
        except Exception as e:
            return {"status": f"error: {e}"}

    def teardown(self) -> bool:
        inspector = self._boto("inspector2")

        console.print(f"[bold]Tearing down Vulnerability Scanning for {self.client_name}...[/bold]")

        try:
            inspector.disable(
                resourceTypes=["EC2", "ECR", "LAMBDA"],
                accountIds=[self.account_id],
            )
            console.print("  Disabled Amazon Inspector for EC2, ECR, Lambda")
        except Exception as e:
            console.print(f"  [yellow]Could not disable Inspector: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Vulnerability Scanning torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        servers = self.client_data["servers"]
        # Inspector: ~$1.50/instance/month for EC2 + minor ECR/Lambda costs
        aws_cost = round(servers * 1.50 + 5.0, 2)  # servers + base ECR/Lambda
        sell_price = 750.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": f"{servers} servers scanned continuously",
        }
