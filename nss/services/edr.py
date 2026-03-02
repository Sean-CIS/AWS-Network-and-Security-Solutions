"""Endpoint Detection & Response — GuardDuty Runtime Monitoring (for AWS workloads)."""

from nss.services.base import BaseService, console


class EdrService(BaseService):
    name = "edr"
    aws_services_used = ["guardduty", "ssm"]
    description = "EDR for AWS workloads via GuardDuty Runtime Monitoring + SSM"

    def deploy(self) -> dict:
        console.print(f"[bold]Deploying EDR for {self.client_name}...[/bold]")
        resources = {}

        # 1. Ensure GuardDuty is enabled with runtime monitoring
        gd = self._boto("guardduty")
        try:
            detectors = gd.list_detectors()
            if detectors.get("DetectorIds"):
                detector_id = detectors["DetectorIds"][0]
                # Enable runtime monitoring features
                gd.update_detector(
                    DetectorId=detector_id,
                    Features=[
                        {"Name": "RUNTIME_MONITORING", "Status": "ENABLED",
                         "AdditionalConfiguration": [
                             {"Name": "ECS_FARGATE_AGENT_MANAGEMENT", "Status": "ENABLED"},
                             {"Name": "EC2_AGENT_MANAGEMENT", "Status": "ENABLED"},
                         ]},
                    ],
                )
                resources["detector_id"] = detector_id
                console.print(f"  Enabled runtime monitoring on detector: {detector_id}")
            else:
                console.print("  [yellow]No GuardDuty detector found. Deploy IDS/IPS first: nss deploy ids-ips[/yellow]")
        except Exception as e:
            console.print(f"  [yellow]GuardDuty runtime: {e}[/yellow]")

        # 2. Ensure SSM agent is configured for fleet management
        ssm = self._boto("ssm")
        try:
            # Create a resource group for managed instances
            instances = ssm.describe_instance_information(MaxResults=50)
            managed = instances.get("InstanceInformationList", [])
            resources["managed_instances"] = len(managed)
            console.print(f"  SSM-managed instances found: {len(managed)}")

            if managed:
                for inst in managed[:5]:  # Show first 5
                    status = "online" if inst["PingStatus"] == "Online" else "offline"
                    console.print(f"    {inst['InstanceId']}: {status} ({inst.get('PlatformName', 'unknown')})")
                if len(managed) > 5:
                    console.print(f"    ... and {len(managed) - 5} more")
        except Exception as e:
            console.print(f"  [yellow]SSM: {e}[/yellow]")

        # 3. Note about endpoint EDR for workstations
        console.print()
        console.print("  [bold]Note on workstation EDR:[/bold]")
        console.print("  AWS does not provide EDR for Windows/Mac/Linux workstations.")
        console.print("  For endpoint coverage, pair this with a third-party EDR:")
        console.print("    - Huntress: ~$3-6/endpoint/mo (MSP-friendly)")
        console.print("    - CrowdStrike: ~$5-15/endpoint/mo")
        console.print("    - SentinelOne: ~$5-12/endpoint/mo")
        console.print("    - Bitdefender: ~$3-5/endpoint/mo")

        self._save_service_state("active", resources)
        console.print("\n[green]EDR deployed (AWS workloads).[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        result = {"status": "active"}

        detector_id = resources.get("detector_id")
        if detector_id:
            gd = self._boto("guardduty")
            try:
                det = gd.get_detector(DetectorId=detector_id)
                features = {f["Name"]: f["Status"] for f in det.get("Features", [])}
                result["runtime_monitoring"] = features.get("RUNTIME_MONITORING", "unknown")
            except Exception:
                pass

        # Check SSM managed instances
        ssm = self._boto("ssm")
        try:
            instances = ssm.describe_instance_information(MaxResults=50)
            managed = instances.get("InstanceInformationList", [])
            online = sum(1 for i in managed if i["PingStatus"] == "Online")
            result["managed_instances"] = len(managed)
            result["instances_online"] = online
        except Exception:
            pass

        return result

    def teardown(self) -> bool:
        console.print(f"[bold]Tearing down EDR for {self.client_name}...[/bold]")

        state = self._get_service_state()
        resources = state.get("resources", {})

        detector_id = resources.get("detector_id")
        if detector_id:
            gd = self._boto("guardduty")
            try:
                gd.update_detector(
                    DetectorId=detector_id,
                    Features=[
                        {"Name": "RUNTIME_MONITORING", "Status": "DISABLED"},
                    ],
                )
                console.print(f"  Disabled runtime monitoring on detector: {detector_id}")
                console.print("  [dim]GuardDuty detector itself was NOT deleted (may be shared with IDS/IPS).[/dim]")
            except Exception as e:
                console.print(f"  [yellow]GuardDuty: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]EDR torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        servers = self.client_data["servers"]
        endpoints = self.client_data["endpoints"]
        # GuardDuty runtime: ~$0.0015/vCPU-hr. Assume 2 vCPU avg.
        gd_runtime_cost = servers * 2 * 0.0015 * 730  # 730 hrs/month
        # Third-party EDR for workstations: ~$5/endpoint/mo cost
        third_party_cost = endpoints * 5.0
        aws_cost = round(gd_runtime_cost + third_party_cost, 2)
        sell_price = round(endpoints * 20.0 + servers * 30.0, 2)  # $20/endpoint + $30/server
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": f"{servers} servers (GuardDuty runtime) + {endpoints} endpoints (third-party)",
        }
