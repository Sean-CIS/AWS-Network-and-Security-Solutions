"""SIEM / Log Management — OpenSearch + CloudWatch Logs + CloudTrail."""

from nss.services.base import BaseService, console


class SiemService(BaseService):
    name = "siem"
    aws_services_used = ["opensearch", "logs", "cloudtrail"]
    description = "SIEM and log management via OpenSearch, CloudWatch Logs, and CloudTrail"

    def deploy(self) -> dict:
        console.print(f"[bold]Deploying SIEM for {self.client_name}...[/bold]")
        resources = {}

        # 1. Create CloudWatch log group for security logs
        logs = self._boto("logs")
        log_group = f"/nss/{self.client_name}/security"
        try:
            logs.create_log_group(
                logGroupName=log_group,
                retentionInDays=90,
                tags=self._tag_dict(),
            )
            console.print(f"  Created log group: {log_group}")
            resources["log_group"] = log_group
        except logs.exceptions.ResourceAlreadyExistsException:
            console.print(f"  Log group already exists: {log_group}")
            resources["log_group"] = log_group

        # 2. Enable CloudTrail
        ct = self._boto("cloudtrail")
        trail_name = f"nss-{self.client_name}-trail"
        try:
            # Need an S3 bucket for CloudTrail — create one
            s3 = self._boto("s3")
            bucket_name = f"nss-{self.client_name}-cloudtrail-{self.account_id}"
            try:
                if self.region == "us-east-1":
                    s3.create_bucket(Bucket=bucket_name)
                else:
                    s3.create_bucket(
                        Bucket=bucket_name,
                        CreateBucketConfiguration={"LocationConstraint": self.region},
                    )
                # Set bucket policy for CloudTrail
                import json
                policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AWSCloudTrailAclCheck",
                            "Effect": "Allow",
                            "Principal": {"Service": "cloudtrail.amazonaws.com"},
                            "Action": "s3:GetBucketAcl",
                            "Resource": f"arn:aws:s3:::{bucket_name}",
                        },
                        {
                            "Sid": "AWSCloudTrailWrite",
                            "Effect": "Allow",
                            "Principal": {"Service": "cloudtrail.amazonaws.com"},
                            "Action": "s3:PutObject",
                            "Resource": f"arn:aws:s3:::{bucket_name}/AWSLogs/{self.account_id}/*",
                            "Condition": {"StringEquals": {"s3:x-amz-acl": "bucket-owner-full-control"}},
                        },
                    ],
                }
                s3.put_bucket_policy(Bucket=bucket_name, Policy=json.dumps(policy))
                console.print(f"  Created trail bucket: {bucket_name}")
            except Exception:
                console.print(f"  Trail bucket already exists: {bucket_name}")

            resources["trail_bucket"] = bucket_name

            ct.create_trail(
                Name=trail_name,
                S3BucketName=bucket_name,
                IsMultiRegionTrail=True,
                EnableLogFileValidation=True,
                CloudWatchLogsLogGroupArn=f"arn:aws:logs:{self.region}:{self.account_id}:log-group:{log_group}:*",
                Tags=self._tag(),
            )
            ct.start_logging(Name=trail_name)
            console.print(f"  Created and started CloudTrail: {trail_name}")
            resources["trail_name"] = trail_name
        except Exception as e:
            console.print(f"  [yellow]CloudTrail: {e}[/yellow]")

        # 3. Create an OpenSearch domain for log search/analysis
        opensearch = self._boto("opensearch")
        domain_name = f"nss-{self.client_name[:20]}-siem"
        try:
            opensearch.create_domain(
                DomainName=domain_name,
                EngineVersion="OpenSearch_2.11",
                ClusterConfig={
                    "InstanceType": "t3.small.search",
                    "InstanceCount": 1,
                    "DedicatedMasterEnabled": False,
                    "ZoneAwarenessEnabled": False,
                },
                EBSOptions={
                    "EBSEnabled": True,
                    "VolumeType": "gp3",
                    "VolumeSize": 20,
                },
                NodeToNodeEncryptionOptions={"Enabled": True},
                EncryptionAtRestOptions={"Enabled": True},
                DomainEndpointOptions={"EnforceHTTPS": True},
                Tags=self._tag(),
            )
            console.print(f"  Creating OpenSearch domain: {domain_name} (takes 15-20 min)")
            resources["opensearch_domain"] = domain_name
        except Exception as e:
            console.print(f"  [yellow]OpenSearch: {e}[/yellow]")

        self._save_service_state("active", resources)
        console.print("[green]SIEM deployed.[/green]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        result = {"status": "active"}
        resources = state.get("resources", {})

        # Check OpenSearch
        domain = resources.get("opensearch_domain")
        if domain:
            opensearch = self._boto("opensearch")
            try:
                ds = opensearch.describe_domain(DomainName=domain)
                result["opensearch_status"] = "processing" if ds["DomainStatus"]["Processing"] else "active"
                result["opensearch_endpoint"] = ds["DomainStatus"].get("Endpoint", "pending")
            except Exception:
                result["opensearch_status"] = "not found"

        # Check CloudTrail
        trail = resources.get("trail_name")
        if trail:
            ct = self._boto("cloudtrail")
            try:
                ts = ct.get_trail_status(Name=trail)
                result["cloudtrail_logging"] = ts.get("IsLogging", False)
            except Exception:
                result["cloudtrail"] = "not found"

        return result

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})

        console.print(f"[bold]Tearing down SIEM for {self.client_name}...[/bold]")

        # Delete OpenSearch domain
        domain = resources.get("opensearch_domain")
        if domain:
            try:
                self._boto("opensearch").delete_domain(DomainName=domain)
                console.print(f"  Deleting OpenSearch domain: {domain}")
            except Exception as e:
                console.print(f"  [yellow]OpenSearch: {e}[/yellow]")

        # Stop and delete CloudTrail
        trail = resources.get("trail_name")
        if trail:
            ct = self._boto("cloudtrail")
            try:
                ct.stop_logging(Name=trail)
                ct.delete_trail(Name=trail)
                console.print(f"  Deleted CloudTrail: {trail}")
            except Exception as e:
                console.print(f"  [yellow]CloudTrail: {e}[/yellow]")

        # Delete log group
        log_group = resources.get("log_group")
        if log_group:
            try:
                self._boto("logs").delete_log_group(logGroupName=log_group)
                console.print(f"  Deleted log group: {log_group}")
            except Exception as e:
                console.print(f"  [yellow]Log group: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]SIEM torn down.[/green]")
        console.print(f"  [yellow]Note: S3 bucket '{resources.get('trail_bucket', 'N/A')}' was NOT deleted (contains logs). Delete manually if desired.[/yellow]")
        return True

    def estimate_cost(self) -> dict:
        # OpenSearch t3.small: ~$0.036/hr = ~$26/mo. EBS 20GB gp3: ~$1.60/mo
        # CloudWatch Logs: ~10GB/mo at $0.50/GB = $5
        # CloudTrail: first trail free, S3 storage minimal
        opensearch_cost = 26.0 + 1.60
        log_cost = 10 * 0.50
        s3_cost = 5.0  # ~200GB trail data at $0.023/GB
        aws_cost = round(opensearch_cost + log_cost + s3_cost, 2)
        sell_price = 3000.0
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1),
            "detail": "OpenSearch (t3.small) + CloudWatch Logs + CloudTrail",
        }
