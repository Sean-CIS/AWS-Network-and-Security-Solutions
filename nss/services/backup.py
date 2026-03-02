"""Backup & Disaster Recovery — AWS Backup + Elastic Disaster Recovery."""

from nss.services.base import BaseService, console


class BackupService(BaseService):
    name = "backup"
    aws_services_used = ["backup"]
    description = "Backup and disaster recovery via AWS Backup"

    def deploy(self) -> dict:
        backup = self._boto("backup")

        console.print(f"[bold]Deploying Backup & DR for {self.client_name}...[/bold]")
        resources = {}

        # 1. Create a backup vault
        vault_name = f"nss-{self.client_name}-vault"
        try:
            backup.create_backup_vault(
                BackupVaultName=vault_name,
                BackupVaultTags=self._tag_dict(),
            )
            console.print(f"  Created backup vault: {vault_name}")
            resources["vault_name"] = vault_name
        except backup.exceptions.AlreadyExistsException:
            console.print(f"  Vault already exists: {vault_name}")
            resources["vault_name"] = vault_name

        # 2. Create backup plan — daily backups, 30-day retention, monthly long-term
        plan_name = f"nss-{self.client_name}-plan"
        try:
            plan = backup.create_backup_plan(
                BackupPlan={
                    "BackupPlanName": plan_name,
                    "Rules": [
                        {
                            "RuleName": "daily-backup",
                            "TargetBackupVaultName": vault_name,
                            "ScheduleExpression": "cron(0 3 * * ? *)",  # 3 AM UTC daily
                            "StartWindowMinutes": 60,
                            "CompletionWindowMinutes": 180,
                            "Lifecycle": {"DeleteAfterDays": 30},
                        },
                        {
                            "RuleName": "monthly-longterm",
                            "TargetBackupVaultName": vault_name,
                            "ScheduleExpression": "cron(0 3 1 * ? *)",  # 1st of month
                            "StartWindowMinutes": 60,
                            "CompletionWindowMinutes": 360,
                            "Lifecycle": {
                                "MoveToColdStorageAfterDays": 30,
                                "DeleteAfterDays": 365,
                            },
                        },
                    ],
                },
                BackupPlanTags=self._tag_dict(),
            )
            plan_id = plan["BackupPlanId"]
            resources["backup_plan_id"] = plan_id
            console.print(f"  Created backup plan: {plan_name} ({plan_id})")

            # 3. Create selection — backup all tagged resources
            backup.create_backup_selection(
                BackupPlanId=plan_id,
                BackupSelection={
                    "SelectionName": f"nss-{self.client_name}-all-tagged",
                    "IamRoleArn": f"arn:aws:iam::{self.account_id}:role/service-role/AWSBackupDefaultServiceRole",
                    "Conditions": {
                        "StringEquals": [
                            {"ConditionKey": "aws:ResourceTag/NssClient", "ConditionValue": self.client_name}
                        ],
                        "StringNotEquals": [],
                        "StringLike": [],
                        "StringNotLike": [],
                    },
                },
            )
            console.print("  Added selection: all resources tagged NssClient")
        except Exception as e:
            console.print(f"  [yellow]Backup plan: {e}[/yellow]")

        self._save_service_state("active", resources)
        console.print("[green]Backup & DR deployed.[/green]")
        console.print(f"  [dim]Tag your resources with NssClient={self.client_name} to include them in backups.[/dim]")
        return resources

    def status(self) -> dict:
        state = self._get_service_state()
        if not state or state.get("status") != "active":
            return {"status": "not deployed"}

        resources = state.get("resources", {})
        backup = self._boto("backup")
        result = {"status": "active"}

        # Check vault
        vault_name = resources.get("vault_name")
        if vault_name:
            try:
                v = backup.describe_backup_vault(BackupVaultName=vault_name)
                result["vault_recovery_points"] = v.get("NumberOfRecoveryPoints", 0)
            except Exception:
                result["vault"] = "not found"

        # Check recent backup jobs
        try:
            jobs = backup.list_backup_jobs(
                ByBackupVaultName=vault_name,
                MaxResults=5,
            )
            recent = []
            for j in jobs.get("BackupJobs", []):
                recent.append({
                    "resource": j.get("ResourceArn", "")[-40:],
                    "status": j["State"],
                    "created": str(j.get("CreationDate", "")),
                })
            result["recent_jobs"] = recent
        except Exception:
            pass

        return result

    def teardown(self) -> bool:
        state = self._get_service_state()
        resources = state.get("resources", {})
        backup = self._boto("backup")

        console.print(f"[bold]Tearing down Backup & DR for {self.client_name}...[/bold]")

        # Delete backup plan (selections are deleted automatically)
        plan_id = resources.get("backup_plan_id")
        if plan_id:
            try:
                # Must delete selections first
                sels = backup.list_backup_selections(BackupPlanId=plan_id)
                for s in sels.get("BackupSelectionsList", []):
                    backup.delete_backup_selection(
                        BackupPlanId=plan_id,
                        SelectionId=s["SelectionId"],
                    )
                backup.delete_backup_plan(BackupPlanId=plan_id)
                console.print(f"  Deleted backup plan: {plan_id}")
            except Exception as e:
                console.print(f"  [yellow]Backup plan: {e}[/yellow]")

        # Note: We don't delete the vault if it has recovery points
        vault_name = resources.get("vault_name")
        if vault_name:
            try:
                v = backup.describe_backup_vault(BackupVaultName=vault_name)
                if v.get("NumberOfRecoveryPoints", 0) == 0:
                    backup.delete_backup_vault(BackupVaultName=vault_name)
                    console.print(f"  Deleted empty vault: {vault_name}")
                else:
                    console.print(f"  [yellow]Vault '{vault_name}' has {v['NumberOfRecoveryPoints']} recovery points — not deleted.[/yellow]")
                    console.print("  [yellow]Delete recovery points manually first if you want to remove the vault.[/yellow]")
            except Exception as e:
                console.print(f"  [yellow]Vault: {e}[/yellow]")

        self._save_service_state("removed", {})
        console.print("[green]Backup & DR torn down.[/green]")
        return True

    def estimate_cost(self) -> dict:
        servers = self.client_data["servers"]
        data_gb = self.client_data["data_gb"]
        # Warm storage: $0.05/GB, cold: $0.01/GB. ~30 daily snapshots + 12 monthly
        daily_gb = data_gb * 0.10  # ~10% change rate per snapshot (incremental)
        warm_cost = daily_gb * 30 * 0.05  # 30 days warm
        cold_cost = data_gb * 12 * 0.01  # 12 monthly in cold
        aws_cost = round(warm_cost + cold_cost, 2)
        sell_price = round(servers * 150.0, 2)  # $150/server/mo
        return {
            "aws_cost": aws_cost,
            "sell_price": sell_price,
            "margin": round(sell_price - aws_cost, 2),
            "margin_pct": round((1 - aws_cost / sell_price) * 100, 1) if sell_price else 0,
            "detail": f"{servers} servers, {data_gb}GB data, daily + monthly schedule",
        }
