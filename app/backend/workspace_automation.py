import json
import os
from pathlib import Path

import boto3
from dotenv import load_dotenv

import re
from botocore.exceptions import ClientError

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

ROLE_CONFIG = {
    "Finance": ("finance", "Finance"),
    "IT Support": ("it-support", "ITSupport"),
}


def dispatch_workspace_install(role: str, instance_id: str | None = None) -> str:
    if role not in ROLE_CONFIG:
        raise ValueError("Unsupported employee role")

    bucket = os.environ["WORKSPACE_S3_BUCKET"]
    instance_id = instance_id or os.environ["WORKSPACE_INSTANCE_ID"]
    region = os.getenv("AWS_REGION", "eu-central-1")

    folder, script_role = ROLE_CONFIG[role]

    source = {
        "path": (
            f"https://{bucket}.s3.{region}.amazonaws.com/"
            f"packages/{folder}/"
        )
    }

    command = (
        "powershell.exe -NoProfile -NonInteractive "
        "-ExecutionPolicy Bypass "
        f"-File install-workspace-app.ps1 -Role {script_role}"
    )

    ssm = boto3.client("ssm", region_name=region)

    response = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunRemoteScript",
        Parameters={
            "sourceType": ["S3"],
            "sourceInfo": [json.dumps(source)],
            "commandLine": [command],
        },
        TimeoutSeconds=3600,
    )

    return response["Command"]["CommandId"]


def get_workspace_install_status(command_id: str, instance_id: str | None = None) -> dict:
    region = os.getenv("AWS_REGION", "eu-central-1")
    instance_id = instance_id or os.environ["WORKSPACE_INSTANCE_ID"]

    ssm = boto3.client("ssm", region_name=region)

    response = ssm.list_command_invocations(
        CommandId=command_id,
        InstanceId=instance_id,
        Details=True
    )

    invocations = response.get("CommandInvocations", [])

    if not invocations:
        return {"status": "submitted", "error": None}

    invocation = invocations[0]
    status = invocation["Status"]
    plugins = invocation.get("CommandPlugins", [])

    powershell = next(
        (p for p in plugins if p["Name"] == "runPowerShellScript"),
        None
    )

    if status == "Success":
        if (
                powershell
                and powershell["Status"] == "Success"
                and powershell["ResponseCode"] == 0
        ):
            return {"status": "completed", "error": None}

        return {
            "status": "failed",
            "error": "PowerShell installation step did not succeed"
        }

    if status in (
            "Failed",
            "Cancelled",
            "TimedOut",
            "Undeliverable",
            "Terminated",
            "Incomplete"
    ):
        failed_plugin = next(
            (p for p in plugins if p["Status"] != "Success"),
            None
        )

        error = (
                (failed_plugin or {}).get("Output")
                or invocation.get("StatusDetails")
                or status
        )

        return {
            "status": "failed",
            "error": error[:1000]
        }

    return {"status": "submitted", "error": None}


def create_employee_workspace(
        workspace_key: str,
        role: str,
        dry_run: bool = True
) -> str:
    if role not in ROLE_CONFIG:
        raise ValueError("Unsupported employee role")
    role_profiles = {
        "Finance": "innovatech-cs3-workspace-finance-profile",
        "IT Support": "innovatech-cs3-workspace-it-support-profile"
    }

    if not re.fullmatch(r"[a-z0-9-]{1,32}", workspace_key):
        raise ValueError("Invalid workspace identifier")

    region = os.getenv("AWS_REGION", "eu-central-1")
    reference_id = os.environ["WORKSPACE_INSTANCE_ID"]

    ec2 = boto3.client("ec2", region_name=region)

    response = ec2.describe_instances(
        InstanceIds=[reference_id]
    )

    reference = response["Reservations"][0]["Instances"][0]
    root_device = reference["RootDeviceName"]

    root_mapping = next(
        item for item in reference["BlockDeviceMappings"]
        if item["DeviceName"] == root_device
    )

    volume_id = root_mapping["Ebs"]["VolumeId"]

    volume = ec2.describe_volumes(
        VolumeIds=[volume_id]
    )["Volumes"][0]

    tags = [
        {
            "Key": "Name",
            "Value": f"innovatech-cs3-workspace-{workspace_key}"
        },
        {
            "Key": "Project",
            "Value": "case-study-3"
        },
        {
            "Key": "Role",
            "Value": role
        },
        {
            "Key": "ManagedBy",
            "Value": "hr-automation"
        },
        {
            "Key": "WorkspaceKey",
            "Value": workspace_key
        }
    ]

    parameters = {
        "ImageId": reference["ImageId"],
        "InstanceType": reference["InstanceType"],
        "MinCount": 1,
        "MaxCount": 1,
        "ClientToken": f"innovatech-cs3-workspace-{workspace_key}",
        "IamInstanceProfile": {
            "Name": role_profiles[role]
        },
        "NetworkInterfaces": [
            {
                "DeviceIndex": 0,
                "SubnetId": reference["SubnetId"],
                "Groups": [
                    sg["GroupId"]
                    for sg in reference["SecurityGroups"]
                ],
                "AssociatePublicIpAddress": False
            }
        ],
        "MetadataOptions": {
            "HttpEndpoint": "enabled",
            "HttpTokens": "required"
        },
        "BlockDeviceMappings": [
            {
                "DeviceName": root_device,
                "Ebs": {
                    "VolumeSize": volume["Size"],
                    "VolumeType": volume["VolumeType"],
                    "Encrypted": True,
                    "DeleteOnTermination": True
                }
            }
        ],
        "InstanceInitiatedShutdownBehavior": "stop",
        "TagSpecifications": [
            {
                "ResourceType": "instance",
                "Tags": tags
            },
            {
                "ResourceType": "volume",
                "Tags": tags
            }
        ],
        "DryRun": dry_run
    }

    try:
        result = ec2.run_instances(**parameters)
    except ClientError as exc:
        if (
                dry_run
                and exc.response["Error"]["Code"] == "DryRunOperation"
        ):
            return "DRY RUN SUCCESS: EC2 launch permissions verified"
        raise

    return result["Instances"][0]["InstanceId"]


def terminate_employee_workspace(
        instance_id: str,
        workspace_key: str,
        dry_run: bool = True
) -> dict:
    if not re.fullmatch(r"i-[0-9a-f]{8,17}", instance_id):
        raise ValueError("Invalid EC2 instance ID")

    if not re.fullmatch(r"[a-z0-9-]{1,32}", workspace_key):
        raise ValueError("Invalid workspace identifier")

    reference_id = os.environ["WORKSPACE_INSTANCE_ID"]

    if instance_id == reference_id:
        raise ValueError("Cannot terminate the shared Windows reference instance")

    region = os.getenv("AWS_REGION", "eu-central-1")
    ec2 = boto3.client("ec2", region_name=region)

    response = ec2.describe_instances(
        InstanceIds=[instance_id]
    )

    instance = response["Reservations"][0]["Instances"][0]

    tags = {
        tag["Key"]: tag["Value"]
        for tag in instance.get("Tags", [])
    }

    expected_tags = {
        "Project": "case-study-3",
        "ManagedBy": "hr-automation",
        "WorkspaceKey": workspace_key
    }

    for key, expected_value in expected_tags.items():
        if tags.get(key) != expected_value:
            raise ValueError(
                f"Instance ownership verification failed: {key}"
            )

    state = instance["State"]["Name"]

    if state == "terminated":
        return {
            "instance_id": instance_id,
            "status": "terminated"
        }

    if state == "shutting-down":
        return {
            "instance_id": instance_id,
            "status": "terminating"
        }

    if state not in ("pending", "running", "stopping", "stopped"):
        raise ValueError(f"Unsupported instance state: {state}")

    if dry_run:
        try:
            ec2.terminate_instances(
                InstanceIds=[instance_id],
                DryRun=True
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "DryRunOperation":
                return {
                    "instance_id": instance_id,
                    "status": "validated",
                    "instance_state": state,
                    "termination_permission": "verified"
                }
            raise

        raise RuntimeError("AWS did not confirm termination permissions")

    result = ec2.terminate_instances(
        InstanceIds=[instance_id]
    )

    current_state = result["TerminatingInstances"][0]["CurrentState"]["Name"]

    return {
        "instance_id": instance_id,
        "status": (
            "terminated"
            if current_state == "terminated"
            else "terminating"
        )
    }
