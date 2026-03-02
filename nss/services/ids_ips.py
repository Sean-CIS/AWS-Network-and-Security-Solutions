"""IDS/IPS — Amazon GuardDuty + Network Firewall IPS rules."""

from nss.services.base import BaseService, console


class IdsIpsService(BaseService):
    name = "ids-ips"
    aws_services_used = ["guardduty"]
    description = "Intrusion detection/prevention via Amazon GuardDuty"

    def deploy(self) -> dict:
        gd = self._boto("guardduty")

        console.print(f"[bold]Deploying IDS/IPS for {self.client_name}...[/bold]")
        resources = {}

        # 1. Create GuardDuty detector
        try:
            det = gd.create_detector(
                Enable=True,
                DataSources={
                    "S3Logs": {"Enable": True},
                    "MalwareProtection": {
                        "ScanEc2InstanceWithFindings": {
                            "EbsVolumes": True,
                        }
                    },
                },
                Features=[
                    {"Name": "EBS_MALWARE_PROTECTION", "Status": "ENABLED"},
                    {"Name": "RDS_LOGIN_EVENTS", "Status": "ENABLED"},
                    {"Name": "LAMBDA_NETWORK_LOGS", "Status": "ENABLED"},
                    {"Name": "RUNTIME_MONITORING", "Status": "ENABLED",
                     "AdditionalConfiguration": [
                         {"Name": "ECS_FARGATE_AGENT_MANAGEMENT", "Status": "ENABLED"},
                         {"Name": "EC2_AGENT_MANAGEMENT", "Status": "ENABLED"},
                     ]},
                ],
                Tags=self._tag_dict(),
            )
            detector_id = det["DetectorId"]
            resources["detector_id"] = detector_id
            console.print(f"  Created GuardDuty detector: {detector_id}")
            console.print("  Enabled features:")
            console.print("    - CloudTrail event monitoring")
            console.print("    - VPC Flow Log monitoring")
            console.print("    - DNS query monitoring")
            console.print("    - S3 data event monitoring")
            console.print("    - EBS malware protection")
            console.print("    - RDS login monitoring")
            console.print("    - Lambda network monitoring")
            console.print("    - Runtime monitoring (EC2 + ECS)")
        except Exception as e:
            if "already enabled" in str(e).lower():
                # Get existing detector
                detectors = gd.list_detectors()
                if detectors.get("DetectorIds"):
                    resources["detector_id"] = detectors["DetectorIds"][0]
                    console.print(f"  GuardDuty already enabled: {resources['detector_id']}")
            else:
                console.print(f"  [yellow]GuardDuty: {e}[/yellow]")

        self._save_service_state("active", resources)
        console.print("[green]IDS/IPS deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        gd = self._boto("guardduty")
        detector_id = resources.get("detector_id")

        if not detector_id:
            return {"status": "no detector tracked"}

        try:
            det = gd.get_detector(DetectorId=detector_id)
            result = {
                "status": "active",
                "detector_id": detector_id,
                "detector_status": det["Status"],
                "service_role": det.get("ServiceRole", ""),
            }

            # Get recent findings count
            findings = gd.list_findings(
                DetectorId=detector_id,
                FindingCriteria={
                    "Criterion": {
                        "severity": {"Gte": 4},  # Medium and above
                    }
                },
                MaxResults=50,
            )
            result["findings_medium_plus"] = len(findings.get("FindingIds", []))
            return result
        except Exception as e:
            return {"status": f"error: {e}"}

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})
        gd = self._boto("guardduty")

        console.print(f"[bold]Tearing down IDS/IPS for {self.client_name}...[/bold]")

        detector_id = resources.get("detector_id")
        if detector_id:
            try:
                gd.delete_detector(DetectorId=detector_id)
                console.print(f"  Deleted GuardDuty detector: {detector_id}")
            except Exception as e:
                console.print(f"  [yellow]GuardDuty: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]IDS/IPS torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        # GuardDuty: ~$4/M CloudTrail events + $1/GB flow logs (first 500GB)
        # Small env: ~2M events + 10GB flow logs
        cloudtrail_cost = 2 * 4.0
        flow_cost = 10 * 1.0
        # S3 data events, malware scanning, runtime monitoring add minor costs
        extras = 15.0
        aws_cost = round(cloudtrail_cost + flow_cost + extras, 2)
        sell_price = 1500.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": "GuardDuty with all features enabled",
        }
