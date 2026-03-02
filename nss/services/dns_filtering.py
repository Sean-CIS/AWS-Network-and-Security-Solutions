"""DNS Filtering — Route 53 DNS Firewall."""

from nss.services.base import BaseService, console


class DnsFilteringService(BaseService):
    name = "dns-filtering"
    aws_services_used = ["route53resolver"]
    description = "DNS-layer filtering via Route 53 DNS Firewall"

    def deploy(self) -> dict:
        client = self._boto("route53resolver")

        console.print(f"[bold]Deploying DNS Filtering for {self.client_name}...[/bold]")

        # Create a firewall rule group
        rg = client.create_firewall_rule_group(
            Name=f"nss-{self.client_name}-dns-filter",
            Tags=self._tag(),
        )
        rule_group_id = rg["FirewallRuleGroup"]["Id"]
        console.print(f"  Created rule group: {rule_group_id}")

        # Add rules using AWS-managed domain lists
        managed_lists = client.list_firewall_domain_lists()
        for dl in managed_lists.get("FirewallDomainLists", []):
            if "malware" in dl["Name"].lower() or "botnet" in dl["Name"].lower():
                client.create_firewall_rule(
                    FirewallRuleGroupId=rule_group_id,
                    FirewallDomainListId=dl["Id"],
                    Priority=100,
                    Action="BLOCK",
                    BlockResponse="NODATA",
                    Name=f"block-{dl['Name'][:50]}",
                )
                console.print(f"  Added block rule for: {dl['Name']}")

        # Associate the rule group with the VPC
        resources = {"rule_group_id": rule_group_id}

        if self.vpc_id:
            assoc = client.associate_firewall_rule_group(
                FirewallRuleGroupId=rule_group_id,
                VpcId=self.vpc_id,
                Priority=101,
                Name=f"nss-{self.client_name}-dns-assoc",
                Tags=self._tag(),
            )
            resources["association_id"] = assoc["FirewallRuleGroupAssociation"]["Id"]
            console.print(f"  Associated with VPC: {self.vpc_id}")
        else:
            console.print("  [yellow]No VPC ID set — skipping VPC association. Set with: nss client add ... --vpc-id[/yellow]")

        self._save_service_state("active", resources)
        console.print("[green]DNS Filtering deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        client = self._boto("route53resolver")
        rg_id = state.get("resources", {}).get("rule_group_id")
        if not rg_id:
            return {"status": "no resources tracked"}

        try:
            rg = client.get_firewall_rule_group(FirewallRuleGroupId=rg_id)
            rules = client.list_firewall_rules(FirewallRuleGroupId=rg_id)
            return {
                "status": "active",
                "rule_group_id": rg_id,
                "rule_group_status": rg["FirewallRuleGroup"]["Status"],
                "rule_count": len(rules.get("FirewallRules", [])),
            }
        except client.exceptions.ResourceNotFoundException:
            return {"status": "resource missing — redeploy needed"}

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})
        client = self._boto("route53resolver")

        console.print(f"[bold]Tearing down DNS Filtering for {self.client_name}...[/bold]")

        # Disassociate from VPC first
        assoc_id = resources.get("association_id")
        if assoc_id:
            try:
                client.disassociate_firewall_rule_group(FirewallRuleGroupAssociationId=assoc_id)
                console.print(f"  Disassociated from VPC: {assoc_id}")
            except Exception as e:
                console.print(f"  [yellow]Could not disassociate: {e}[/yellow]")

        # Delete rules then rule group
        rg_id = resources.get("rule_group_id")
        if rg_id:
            try:
                rules = client.list_firewall_rules(FirewallRuleGroupId=rg_id)
                for rule in rules.get("FirewallRules", []):
                    client.delete_firewall_rule(
                        FirewallRuleGroupId=rg_id,
                        FirewallDomainListId=rule["FirewallDomainListId"],
                    )
                client.delete_firewall_rule_group(FirewallRuleGroupId=rg_id)
                console.print(f"  Deleted rule group: {rg_id}")
            except Exception as e:
                console.print(f"  [yellow]Could not delete rule group: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]DNS Filtering torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        users = self.client_data["users"]
        # ~1000 queries/user/day * 30 days = 30k queries/user/month
        queries_millions = (users * 30000) / 1_000_000
        aws_cost = round(queries_millions * 0.60 + 1.00, 2)  # queries + rule group
        sell_price = round(users * 5.0, 2)  # $5/user/month
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": f"{users} users, ~{queries_millions:.1f}M queries/mo",
        }
