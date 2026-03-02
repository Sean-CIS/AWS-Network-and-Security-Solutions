"""VPN Solutions — AWS Client VPN + Site-to-Site VPN."""

from nss.services.base import BaseService, console


class VpnService(BaseService):
    name = "vpn"
    aws_services_used = ["ec2"]
    description = "VPN via AWS Client VPN and Site-to-Site VPN"

    def deploy(self) -> dict:
        ec2 = self._boto("ec2")

        console.print(f"[bold]Deploying VPN for {self.client_name}...[/bold]")
        resources = {}

        if not self.vpc_id:
            console.print("[red]VPC ID required for VPN. Set with: nss client add ... --vpc-id[/red]")
            return {}

        # Client VPN requires a server certificate in ACM.
        # We'll create the endpoint config but the user needs to provide certs.

        console.print("  [bold]Client VPN Setup[/bold]")
        console.print("  Prerequisites needed:")
        console.print("    1. Server certificate uploaded to ACM")
        console.print("    2. Client certificate (for mutual auth) or AD/SAML config")
        console.print()

        # Create CloudWatch log group for VPN connection logging
        logs = self._boto("logs")
        log_group = f"/nss/{self.client_name}/vpn"
        try:
            logs.create_log_group(
                logGroupName=log_group,
                retentionInDays=30,
                tags=self._tag_dict(),
            )
            console.print(f"  Created VPN log group: {log_group}")
            resources["log_group"] = log_group
        except logs.exceptions.ResourceAlreadyExistsException:
            resources["log_group"] = log_group

        # Create security group for VPN
        try:
            sg = ec2.create_security_group(
                GroupName=f"nss-{self.client_name}-vpn-sg",
                Description=f"NSS VPN security group for {self.client_name}",
                VpcId=self.vpc_id,
                TagSpecifications=[{
                    "ResourceType": "security-group",
                    "Tags": self._tag(),
                }],
            )
            sg_id = sg["GroupId"]
            resources["security_group_id"] = sg_id
            console.print(f"  Created security group: {sg_id}")

            # Allow VPN traffic (UDP 443 + TCP 443)
            ec2.authorize_security_group_ingress(
                GroupId=sg_id,
                IpPermissions=[
                    {"IpProtocol": "udp", "FromPort": 443, "ToPort": 443,
                     "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "VPN UDP"}]},
                    {"IpProtocol": "tcp", "FromPort": 443, "ToPort": 443,
                     "IpRanges": [{"CidrIp": "0.0.0.0/0", "Description": "VPN TCP"}]},
                ],
            )
            console.print("  Configured VPN ingress rules")
        except Exception as e:
            console.print(f"  [yellow]Security group: {e}[/yellow]")

        resources["vpn_status"] = "security_group_ready"
        console.print()
        console.print("  [bold]To complete VPN setup:[/bold]")
        console.print("    1. Upload server cert to ACM:")
        console.print("       aws acm import-certificate --certificate file://server.crt \\")
        console.print("         --private-key file://server.key --certificate-chain file://ca.crt")
        console.print("    2. Create the Client VPN endpoint:")
        console.print(f"       aws ec2 create-client-vpn-endpoint \\")
        console.print(f"         --server-certificate-arn <cert-arn> \\")
        console.print(f"         --client-cidr-block 10.100.0.0/16 \\")
        console.print(f"         --authentication-options Type=certificate-authentication,MutualAuthentication={{ClientRootCertificateChainArn=<client-ca-arn>}} \\")
        console.print(f"         --connection-log-options Enabled=true,CloudwatchLogGroup={log_group} \\")
        if resources.get("security_group_id"):
            console.print(f"         --security-group-ids {resources['security_group_id']} \\")
        console.print(f"         --vpc-id {self.vpc_id}")

        self._save_service_state("active", resources)
        console.print("\n[green]VPN prerequisites deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        result = {"status": "active", "vpn_status": resources.get("vpn_status", "unknown")}

        # Check for existing Client VPN endpoints
        ec2 = self._boto("ec2")
        try:
            endpoints = ec2.describe_client_vpn_endpoints()
            nss_endpoints = [
                e for e in endpoints.get("ClientVpnEndpoints", [])
                if any(t.get("Key") == "NssClient" and t.get("Value") == self.client_name
                       for t in e.get("Tags", []))
            ]
            result["client_vpn_endpoints"] = len(nss_endpoints)
            if nss_endpoints:
                for ep in nss_endpoints:
                    result[f"endpoint_{ep['ClientVpnEndpointId']}"] = ep["Status"]["Code"]
        except Exception:
            pass

        return result

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})

        console.print(f"[bold]Tearing down VPN for {self.client_name}...[/bold]")

        ec2 = self._boto("ec2")

        # Delete security group
        sg_id = resources.get("security_group_id")
        if sg_id:
            try:
                ec2.delete_security_group(GroupId=sg_id)
                console.print(f"  Deleted security group: {sg_id}")
            except Exception as e:
                console.print(f"  [yellow]Security group: {e}[/yellow]")

        # Delete log group
        log_group = resources.get("log_group")
        if log_group:
            try:
                self._boto("logs").delete_log_group(logGroupName=log_group)
                console.print(f"  Deleted log group: {log_group}")
            except Exception as e:
                console.print(f"  [yellow]Log group: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]VPN torn down.[/green]")
        console.print("  [yellow]Note: If you created a Client VPN endpoint manually, delete it separately.[/yellow]")
        return True

    def estimate_cost(self) -> dict:
        users = self.client_data["users"]
        # Client VPN: $0.10/hr endpoint (~$73/mo) + $0.05/hr/connection
        # Assume 8hr/day, 22 days/month per user
        endpoint_cost = 73.0
        per_user_cost = 0.05 * 8 * 22  # $8.80/user/month
        aws_cost = round(endpoint_cost + users * per_user_cost, 2)
        sell_price = round(users * 15.0, 2)  # $15/user/mo
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": f"{users} users, 8hrs/day avg usage",
        }
