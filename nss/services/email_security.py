"""Email Security — SES + Route 53 (SPF/DKIM/DMARC) + third-party gateway."""

from nss.services.base import BaseService, console


class EmailSecurityService(BaseService):
    name = "email-security"
    aws_services_used = ["ses", "route53"]
    description = "Email security via SES, Route 53 DNS authentication, and third-party gateway"

    def deploy(self) -> dict:
        console.print(f"[bold]Deploying Email Security for {self.client_name}...[/bold]")
        resources = {}

        ses = self._boto("ses")

        # 1. Check SES account status
        try:
            account = ses.get_account()
            sending = account.get("SendingEnabled", False)
            resources["ses_sending_enabled"] = sending
            console.print(f"  SES sending: {'enabled' if sending else 'sandbox mode'}")
            if not sending:
                console.print("  [yellow]Request production access: aws ses put-account-details ...[/yellow]")
        except Exception as e:
            console.print(f"  [yellow]SES: {e}[/yellow]")

        # 2. Create email identity (domain verification)
        console.print()
        console.print("  [bold]Domain Authentication Setup[/bold]")
        console.print("  To authenticate a domain, run:")
        console.print(f"    nss email-verify {self.client_name} --domain example.com")
        console.print()
        console.print("  This will configure:")
        console.print("    - SPF record (authorize SES to send)")
        console.print("    - DKIM signing (email integrity)")
        console.print("    - DMARC policy (reject spoofed email)")

        # 3. Set up receipt rule set for inbound filtering
        try:
            ses.create_receipt_rule_set(
                RuleSetName=f"nss-{self.client_name}-inbound",
            )
            resources["receipt_rule_set"] = f"nss-{self.client_name}-inbound"
            console.print(f"  Created receipt rule set: nss-{self.client_name}-inbound")

            # Add a spam/virus scanning rule
            ses.create_receipt_rule(
                RuleSetName=f"nss-{self.client_name}-inbound",
                Rule={
                    "Name": "scan-and-deliver",
                    "Enabled": True,
                    "ScanEnabled": True,
                    "Actions": [
                        {
                            "S3Action": {
                                "BucketName": f"nss-{self.client_name}-email",
                                "ObjectKeyPrefix": "inbound/",
                            }
                        }
                    ],
                },
            )
            console.print("  Added inbound scanning rule (spam + virus)")
        except Exception as e:
            console.print(f"  [yellow]Receipt rules: {e}[/yellow]")

        # 4. Third-party gateway recommendation
        console.print()
        console.print("  [bold]Recommended: Add a third-party email gateway[/bold]")
        console.print("  AWS SES handles sending and basic inbound scanning,")
        console.print("  but for full email security (advanced anti-phishing,")
        console.print("  sandboxing, URL rewriting), add one of:")
        console.print("    - SpamTitan: ~$2/user/mo (best MSP value)")
        console.print("    - Barracuda Email Protection: ~$7/user/mo")
        console.print("    - Proofpoint Essentials: ~$4/user/mo")

        self._save_service_state("active", resources)
        console.print("\n[green]Email Security deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        result = {"status": "active"}

        ses = self._boto("ses")

        # Check verified identities
        try:
            identities = ses.list_email_identities()
            verified = [i for i in identities.get("EmailIdentities", [])
                       if i.get("SendingEnabled")]
            result["verified_domains"] = len(verified)
        except Exception:
            pass

        # Check account sending
        try:
            account = ses.get_account()
            result["sending_enabled"] = account.get("SendingEnabled", False)
            quota = account.get("SendQuota", {})
            result["send_rate"] = quota.get("MaxSendRate", 0)
        except Exception:
            pass

        result["receipt_rule_set"] = resources.get("receipt_rule_set", "none")
        return result

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})

        console.print(f"[bold]Tearing down Email Security for {self.client_name}...[/bold]")

        ses = self._boto("ses")

        # Delete receipt rule set
        rule_set = resources.get("receipt_rule_set")
        if rule_set:
            try:
                # Deactivate first
                try:
                    ses.set_active_receipt_rule_set()
                except Exception:
                    pass
                # Delete rules in the set
                try:
                    rules = ses.describe_receipt_rule_set(RuleSetName=rule_set)
                    for rule in rules.get("Rules", []):
                        ses.delete_receipt_rule(RuleSetName=rule_set, RuleName=rule["Name"])
                except Exception:
                    pass
                ses.delete_receipt_rule_set(RuleSetName=rule_set)
                console.print(f"  Deleted receipt rule set: {rule_set}")
            except Exception as e:
                console.print(f"  [yellow]Receipt rule set: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Email Security torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        users = self.client_data["users"]
        # SES: $0.10/1000 emails. ~100 emails/user/day = 3000/user/month
        ses_cost = (users * 3000 / 1000) * 0.10
        # Route 53 hosted zone: $0.50/mo
        route53_cost = 0.50
        # Third-party gateway (SpamTitan): ~$2/user/mo
        gateway_cost = users * 2.0
        aws_cost = round(ses_cost + route53_cost + gateway_cost, 2)
        sell_price = round(users * 8.0, 2)  # $8/user/month
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": f"{users} users, SES + Route 53 + SpamTitan gateway",
        }
