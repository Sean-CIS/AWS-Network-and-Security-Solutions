"""Network Monitoring — CloudWatch + VPC Flow Logs."""

from nss.services.base import BaseService, console


class MonitoringService(BaseService):
    name = "monitoring"
    aws_services_used = ["cloudwatch", "logs", "ec2"]
    description = "Network monitoring via CloudWatch dashboards, alarms, and VPC Flow Logs"

    def deploy(self) -> dict:
        console.print(f"[bold]Deploying Network Monitoring for {self.client_name}...[/bold]")
        resources = {}

        logs = self._boto("logs")
        cw = self._boto("cloudwatch")

        # 1. Create log group for VPC Flow Logs
        flow_log_group = f"/nss/{self.client_name}/vpc-flow-logs"
        try:
            logs.create_log_group(
                logGroupName=flow_log_group,
                retentionInDays=30,
                tags=self._tag_dict(),
            )
            console.print(f"  Created flow log group: {flow_log_group}")
        except logs.exceptions.ResourceAlreadyExistsException:
            console.print(f"  Flow log group exists: {flow_log_group}")
        resources["flow_log_group"] = flow_log_group

        # 2. Enable VPC Flow Logs (if VPC is set)
        if self.vpc_id:
            ec2 = self._boto("ec2")
            try:
                fl = ec2.create_flow_logs(
                    ResourceIds=[self.vpc_id],
                    ResourceType="VPC",
                    TrafficType="ALL",
                    LogDestinationType="cloud-watch-logs",
                    LogGroupName=flow_log_group,
                    MaxAggregationInterval=60,
                    TagSpecifications=[{
                        "ResourceType": "vpc-flow-log",
                        "Tags": self._tag(),
                    }],
                )
                flow_log_ids = [f["FlowLogId"] for f in fl.get("FlowLogs", [])] if "FlowLogs" in fl else fl.get("FlowLogIds", [])
                if flow_log_ids:
                    resources["flow_log_ids"] = flow_log_ids
                    console.print(f"  Enabled VPC Flow Logs: {flow_log_ids}")
                elif fl.get("Unsuccessful"):
                    console.print(f"  [yellow]Flow log issue: {fl['Unsuccessful'][0].get('Error', {}).get('Message', 'unknown')}[/yellow]")
            except Exception as e:
                console.print(f"  [yellow]VPC Flow Logs: {e}[/yellow]")
        else:
            console.print("  [yellow]No VPC ID — skipping flow logs. Set with: nss client add ... --vpc-id[/yellow]")

        # 3. Create CloudWatch dashboard
        import json
        dashboard_name = f"nss-{self.client_name}-network"
        dashboard_body = {
            "widgets": [
                {
                    "type": "metric",
                    "x": 0, "y": 0, "width": 12, "height": 6,
                    "properties": {
                        "title": "Network In/Out (All EC2)",
                        "metrics": [
                            ["AWS/EC2", "NetworkIn", {"stat": "Sum", "period": 300}],
                            ["AWS/EC2", "NetworkOut", {"stat": "Sum", "period": 300}],
                        ],
                        "region": self.region,
                        "view": "timeSeries",
                    },
                },
                {
                    "type": "metric",
                    "x": 12, "y": 0, "width": 12, "height": 6,
                    "properties": {
                        "title": "CPU Utilization (All EC2)",
                        "metrics": [
                            ["AWS/EC2", "CPUUtilization", {"stat": "Average", "period": 300}],
                        ],
                        "region": self.region,
                        "view": "timeSeries",
                    },
                },
                {
                    "type": "log",
                    "x": 0, "y": 6, "width": 24, "height": 6,
                    "properties": {
                        "title": "Rejected VPC Traffic (Last Hour)",
                        "query": f"SOURCE '{flow_log_group}' | fields @timestamp, srcAddr, dstAddr, dstPort, action | filter action = 'REJECT' | sort @timestamp desc | limit 50",
                        "region": self.region,
                        "view": "table",
                    },
                },
            ],
        }
        try:
            cw.put_dashboard(
                DashboardName=dashboard_name,
                DashboardBody=json.dumps(dashboard_body),
            )
            console.print(f"  Created dashboard: {dashboard_name}")
            resources["dashboard"] = dashboard_name
        except Exception as e:
            console.print(f"  [yellow]Dashboard: {e}[/yellow]")

        # 4. Create alarms
        alarms_created = []

        # High CPU alarm
        try:
            cw.put_metric_alarm(
                AlarmName=f"nss-{self.client_name}-high-cpu",
                MetricName="CPUUtilization",
                Namespace="AWS/EC2",
                Statistic="Average",
                Period=300,
                EvaluationPeriods=3,
                Threshold=85.0,
                ComparisonOperator="GreaterThanThreshold",
                AlarmDescription=f"[NSS] High CPU for client {self.client_name}",
                Tags=self._tag(),
            )
            alarms_created.append(f"nss-{self.client_name}-high-cpu")
        except Exception as e:
            console.print(f"  [yellow]CPU alarm: {e}[/yellow]")

        # High network traffic alarm
        try:
            cw.put_metric_alarm(
                AlarmName=f"nss-{self.client_name}-high-network",
                MetricName="NetworkIn",
                Namespace="AWS/EC2",
                Statistic="Sum",
                Period=300,
                EvaluationPeriods=2,
                Threshold=1_000_000_000,  # 1GB in 5 min
                ComparisonOperator="GreaterThanThreshold",
                AlarmDescription=f"[NSS] High inbound traffic for client {self.client_name}",
                Tags=self._tag(),
            )
            alarms_created.append(f"nss-{self.client_name}-high-network")
        except Exception as e:
            console.print(f"  [yellow]Network alarm: {e}[/yellow]")

        if alarms_created:
            resources["alarms"] = alarms_created
            console.print(f"  Created {len(alarms_created)} alarm(s)")

        self._save_service_state("active", resources)
        console.print("[green]Network Monitoring deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        cw = self._boto("cloudwatch")
        result = {"status": "active"}

        # Check alarms
        alarms = resources.get("alarms", [])
        if alarms:
            try:
                resp = cw.describe_alarms(AlarmNames=alarms)
                for a in resp.get("MetricAlarms", []):
                    result[f"alarm_{a['AlarmName']}"] = a["StateValue"]
            except Exception:
                pass

        result["dashboard"] = resources.get("dashboard", "none")
        result["flow_log_group"] = resources.get("flow_log_group", "none")
        return result

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})

        console.print(f"[bold]Tearing down Network Monitoring for {self.client_name}...[/bold]")

        cw = self._boto("cloudwatch")

        # Delete alarms
        alarms = resources.get("alarms", [])
        if alarms:
            try:
                cw.delete_alarms(AlarmNames=alarms)
                console.print(f"  Deleted {len(alarms)} alarm(s)")
            except Exception as e:
                console.print(f"  [yellow]Alarms: {e}[/yellow]")

        # Delete dashboard
        dashboard = resources.get("dashboard")
        if dashboard:
            try:
                cw.delete_dashboards(DashboardNames=[dashboard])
                console.print(f"  Deleted dashboard: {dashboard}")
            except Exception as e:
                console.print(f"  [yellow]Dashboard: {e}[/yellow]")

        # Delete VPC Flow Logs
        flow_log_ids = resources.get("flow_log_ids", [])
        if flow_log_ids:
            try:
                self._boto("ec2").delete_flow_logs(FlowLogIds=flow_log_ids)
                console.print(f"  Deleted flow logs: {flow_log_ids}")
            except Exception as e:
                console.print(f"  [yellow]Flow logs: {e}[/yellow]")

        # Delete log group
        log_group = resources.get("flow_log_group")
        if log_group:
            try:
                self._boto("logs").delete_log_group(logGroupName=log_group)
                console.print(f"  Deleted log group: {log_group}")
            except Exception as e:
                console.print(f"  [yellow]Log group: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Network Monitoring torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        # Dashboard: $3/mo (first 3 free). Alarms: $0.10 each. Flow logs: ~$0.50/GB
        dashboard_cost = 3.0
        alarm_cost = 2 * 0.10
        flow_log_gb = 5  # ~5GB/mo for small env
        flow_cost = flow_log_gb * 0.50
        aws_cost = round(dashboard_cost + alarm_cost + flow_cost, 2)
        sell_price = 750.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": "CloudWatch dashboard + alarms + VPC Flow Logs",
        }
