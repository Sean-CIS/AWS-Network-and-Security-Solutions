"""DDoS Protection — AWS Shield Standard + WAF."""

from nss.services.base import BaseService, console


class DdosProtectionService(BaseService):
    name = "ddos-protection"
    aws_services_used = ["wafv2", "shield"]
    description = "DDoS protection via AWS Shield Standard + WAF"

    def deploy(self) -> dict:
        waf = self._boto("wafv2")

        console.print(f"[bold]Deploying DDoS Protection for {self.client_name}...[/bold]")

        # Shield Standard is automatic — nothing to enable.
        console.print("  AWS Shield Standard: [green]automatically active[/green]")

        # Create a WAF Web ACL with rate-limiting rule
        acl = waf.create_web_acl(
            Name=f"nss-{self.client_name}-ddos-waf",
            Scope="REGIONAL",
            DefaultAction={"Allow": {}},
            Rules=[
                {
                    "Name": "rate-limit-5000",
                    "Priority": 1,
                    "Statement": {
                        "RateBasedStatement": {
                            "Limit": 5000,
                            "AggregateKeyType": "IP",
                        }
                    },
                    "Action": {"Block": {}},
                    "VisibilityConfig": {
                        "SampledRequestsEnabled": True,
                        "CloudWatchMetricsEnabled": True,
                        "MetricName": f"nss-{self.client_name}-rate-limit",
                    },
                },
                {
                    "Name": "aws-known-bad-inputs",
                    "Priority": 2,
                    "Statement": {
                        "ManagedRuleGroupStatement": {
                            "VendorName": "AWS",
                            "Name": "AWSManagedRulesKnownBadInputsRuleSet",
                        }
                    },
                    "OverrideAction": {"None": {}},
                    "VisibilityConfig": {
                        "SampledRequestsEnabled": True,
                        "CloudWatchMetricsEnabled": True,
                        "MetricName": f"nss-{self.client_name}-bad-inputs",
                    },
                },
            ],
            VisibilityConfig={
                "SampledRequestsEnabled": True,
                "CloudWatchMetricsEnabled": True,
                "MetricName": f"nss-{self.client_name}-ddos-acl",
            },
            Tags=self._tag(),
        )

        acl_arn = acl["Summary"]["ARN"]
        acl_id = acl["Summary"]["Id"]
        console.print(f"  Created WAF Web ACL: {acl_id}")

        resources = {"web_acl_arn": acl_arn, "web_acl_id": acl_id, "lock_token": acl["Summary"]["LockToken"]}
        self._save_service_state("active", resources)
        console.print("[green]DDoS Protection deployed.[/green]")
        console.print("  [dim]Attach the Web ACL to your ALB/API Gateway/CloudFront with:[/dim]")
        console.print(f"  [dim]nss associate-waf {self.client_name} --resource-arn <arn>[/dim]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        waf = self._boto("wafv2")
        acl_id = state.get("resources", {}).get("web_acl_id")
        acl_arn = state.get("resources", {}).get("web_acl_arn")
        if not acl_id:
            return {"status": "no resources tracked"}

        try:
            # Need Name, Scope, and Id to get a web ACL
            acl = waf.get_web_acl(
                Name=f"nss-{self.client_name}-ddos-waf",
                Scope="REGIONAL",
                Id=acl_id,
            )
            rule_count = len(acl["WebACL"]["Rules"])
            return {
                "status": "active",
                "shield_standard": "enabled (automatic)",
                "web_acl_id": acl_id,
                "rule_count": rule_count,
            }
        except Exception:
            return {"status": "resource missing — redeploy needed"}

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})
        waf = self._boto("wafv2")

        console.print(f"[bold]Tearing down DDoS Protection for {self.client_name}...[/bold]")

        acl_id = resources.get("web_acl_id")
        if acl_id:
            try:
                # Get fresh lock token
                acl = waf.get_web_acl(
                    Name=f"nss-{self.client_name}-ddos-waf",
                    Scope="REGIONAL",
                    Id=acl_id,
                )
                waf.delete_web_acl(
                    Name=f"nss-{self.client_name}-ddos-waf",
                    Scope="REGIONAL",
                    Id=acl_id,
                    LockToken=acl["LockToken"],
                )
                console.print(f"  Deleted Web ACL: {acl_id}")
            except Exception as e:
                console.print(f"  [yellow]Could not delete Web ACL: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]DDoS Protection torn down.[/green]")
        console.print("  [dim]Shield Standard remains active (it's automatic and free).[/dim]")
        return True

    def estimate_cost(self) -> dict:
        # Shield Standard: free. WAF: $5/ACL + $1/rule * 2 rules + ~$0.60/M requests
        waf_base = 5.0 + 2.0  # ACL + 2 rules
        # Estimate 500k requests/month for small business
        request_cost = 0.5 * 0.60  # 0.5M * $0.60
        aws_cost = round(waf_base + request_cost, 2)
        sell_price = 250.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": "Shield Standard (free) + WAF Web ACL with rate limiting",
        }
