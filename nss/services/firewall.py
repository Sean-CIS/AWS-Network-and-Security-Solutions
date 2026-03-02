"""Managed Firewall — AWS Network Firewall + WAF."""

from nss.services.base import BaseService, console


class FirewallService(BaseService):
    name = "firewall"
    aws_services_used = ["network-firewall"]
    description = "Managed firewall via AWS Network Firewall"

    def deploy(self) -> dict:
        nfw = self._boto("network-firewall")

        console.print(f"[bold]Deploying Managed Firewall for {self.client_name}...[/bold]")

        if not self.vpc_id:
            console.print("[red]VPC ID is required for Network Firewall. Set with: nss client add ... --vpc-id[/red]")
            return {}

        resources = {}

        # 1. Create a stateless rule group (allow established, drop invalid)
        stateless_rg_name = f"nss-{self.client_name}-stateless"
        try:
            slrg = nfw.create_rule_group(
                RuleGroupName=stateless_rg_name,
                Type="STATELESS",
                Capacity=100,
                RuleGroup={
                    "RulesSource": {
                        "StatelessRulesAndCustomActions": {
                            "StatelessRules": [
                                {
                                    "RuleDefinition": {
                                        "MatchAttributes": {
                                            "Protocols": [6],  # TCP
                                            "DestinationPorts": [{"FromPort": 443, "ToPort": 443}],
                                        },
                                        "Actions": ["aws:forward_to_sfe"],
                                    },
                                    "Priority": 1,
                                },
                            ],
                            "CustomActions": [],
                        }
                    }
                },
                Tags=self._tag(),
            )
            resources["stateless_rg_arn"] = slrg["RuleGroupResponse"]["RuleGroupArn"]
            console.print(f"  Created stateless rule group: {stateless_rg_name}")
        except Exception as e:
            console.print(f"  [yellow]Stateless rule group: {e}[/yellow]")

        # 2. Create a stateful rule group (block known bad domains)
        stateful_rg_name = f"nss-{self.client_name}-stateful"
        try:
            sfrg = nfw.create_rule_group(
                RuleGroupName=stateful_rg_name,
                Type="STATEFUL",
                Capacity=100,
                RuleGroup={
                    "RulesSource": {
                        "RulesSourceList": {
                            "Targets": [
                                ".malware.example.com",
                                ".botnet.example.com",
                            ],
                            "TargetTypes": ["HTTP_HOST", "TLS_SNI"],
                            "GeneratedRulesType": "DENYLIST",
                        }
                    }
                },
                Tags=self._tag(),
            )
            resources["stateful_rg_arn"] = sfrg["RuleGroupResponse"]["RuleGroupArn"]
            console.print(f"  Created stateful rule group: {stateful_rg_name}")
        except Exception as e:
            console.print(f"  [yellow]Stateful rule group: {e}[/yellow]")

        # 3. Create firewall policy
        policy_name = f"nss-{self.client_name}-policy"
        try:
            pol = nfw.create_firewall_policy(
                FirewallPolicyName=policy_name,
                FirewallPolicy={
                    "StatelessDefaultActions": ["aws:forward_to_sfe"],
                    "StatelessFragmentDefaultActions": ["aws:forward_to_sfe"],
                    "StatelessRuleGroupReferences": (
                        [{"ResourceArn": resources["stateless_rg_arn"], "Priority": 1}]
                        if "stateless_rg_arn" in resources else []
                    ),
                    "StatefulRuleGroupReferences": (
                        [{"ResourceArn": resources["stateful_rg_arn"]}]
                        if "stateful_rg_arn" in resources else []
                    ),
                },
                Tags=self._tag(),
            )
            resources["policy_arn"] = pol["FirewallPolicyResponse"]["FirewallPolicyArn"]
            console.print(f"  Created firewall policy: {policy_name}")
        except Exception as e:
            console.print(f"  [yellow]Firewall policy: {e}[/yellow]")

        # 4. Create the firewall (requires subnets)
        if "policy_arn" in resources:
            console.print("  [yellow]Network Firewall requires subnet mappings to create.[/yellow]")
            console.print("  [yellow]Use the AWS Console or provide subnet IDs to complete firewall creation.[/yellow]")
            console.print(f"  [dim]Policy ARN: {resources['policy_arn']}[/dim]")
            resources["firewall_status"] = "policy_ready_needs_subnets"

        self._save_service_state("active", resources)
        console.print("[green]Managed Firewall components deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        return {
            "status": "active",
            "policy_arn": resources.get("policy_arn", "none"),
            "firewall_status": resources.get("firewall_status", "unknown"),
            "stateless_rules": "configured" if "stateless_rg_arn" in resources else "none",
            "stateful_rules": "configured" if "stateful_rg_arn" in resources else "none",
        }

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})
        nfw = self._boto("network-firewall")

        console.print(f"[bold]Tearing down Managed Firewall for {self.client_name}...[/bold]")

        # Delete in reverse order: firewall -> policy -> rule groups

        # Delete policy
        policy_arn = resources.get("policy_arn")
        if policy_arn:
            try:
                nfw.delete_firewall_policy(FirewallPolicyArn=policy_arn)
                console.print(f"  Deleted firewall policy")
            except Exception as e:
                console.print(f"  [yellow]Policy: {e}[/yellow]")

        # Delete rule groups
        for key in ["stateful_rg_arn", "stateless_rg_arn"]:
            arn = resources.get(key)
            if arn:
                try:
                    rg_type = "STATEFUL" if "stateful" in key else "STATELESS"
                    nfw.delete_rule_group(RuleGroupArn=arn, Type=rg_type)
                    console.print(f"  Deleted rule group: {key}")
                except Exception as e:
                    console.print(f"  [yellow]{key}: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Managed Firewall torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        # Network Firewall: $0.395/endpoint/hr (~$288/mo) + $0.065/GB processed
        # Estimate 100GB/mo processed for small business
        endpoint_cost = 288.0
        data_cost = 100 * 0.065
        aws_cost = round(endpoint_cost + data_cost, 2)
        sell_price = 500.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": "1 firewall endpoint + ~100GB/mo processed",
        }
