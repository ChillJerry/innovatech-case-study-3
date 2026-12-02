import os
from typing import Literal

import boto3
import httpx
import logging
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from botocore.exceptions import BotoCoreError, ClientError

from auth import require_hr, require_employee
from keycloak_client import (onboard_identity,offboard_identity, find_user, set_temporary_password, set_user_enabled)
from onboarding_email import (generate_temporary_password, send_onboarding_email)
from workspace_automation import (create_employee_workspace, dispatch_workspace_install, get_workspace_install_status, terminate_employee_workspace)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Innovatech HR API",
    version="0.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:8081",
        "http://127.0.0.1:8081"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"]
)


def get_connection():
    host_override = os.getenv("DATABASE_HOST_OVERRIDE")

    connection_options = {
        "row_factory": dict_row
    }

    if host_override:
        connection_options["host"] = host_override

    return psycopg.connect(
        DATABASE_URL,
        **connection_options
    )

WORKSPACE_BASELINE_ASSOCIATION_ID = "ff4033fe-8fa1-4ea6-b059-5a0beafc497d"


def get_workspace_baseline_status(instance_id: str) -> str:
    ssm = boto3.client(
        "ssm",
        region_name=os.getenv("AWS_REGION", "eu-central-1")
    )

    paginator = ssm.get_paginator(
        "describe_instance_associations_status"
    )

    for page in paginator.paginate(InstanceId=instance_id):
        for association in page.get("InstanceAssociationStatusInfos", []):
            if association.get("AssociationId") == WORKSPACE_BASELINE_ASSOCIATION_ID:
                return association.get("Status") or "Pending"

    return "Pending"


def gate_workspace_install_result(result: dict, instance_id: str) -> dict:
    if result["status"] != "completed":
        return result

    baseline_status = get_workspace_baseline_status(instance_id)

    if baseline_status == "Success":
        return result

    if baseline_status in ("Failed", "TimedOut", "Cancelled"):
        return {
            "status": "baseline_failed",
            "error": f"Windows security baseline: {baseline_status}"
        }

    return {
        "status": "baseline_pending",
        "error": None
    }


class EmployeeCreate(BaseModel):
    name: str
    email: EmailStr
    department: str
    role: Literal["Finance", "IT Support"]


@app.get("/")
def home():
    return {
        "message": "Innovatech HR API is running",
        "version": "0.2.0"
    }


@app.get("/health")
def health():
    with get_connection() as conn:
        conn.execute("SELECT 1")

    return {
        "status": "healthy",
        "database": "connected"
    }


@app.get("/employees")
def get_employees(_claims: dict = Depends(require_hr)):
    with get_connection() as conn:
        employees = conn.execute(
            "SELECT * FROM employees ORDER BY id"
        ).fetchall()

    return employees


@app.get("/employees/{employee_id}/workspace")
def get_employee_workspace_status(
        employee_id: int,
        _claims: dict = Depends(require_hr)
):
    try:
        with get_connection() as conn:
            employee = conn.execute(
                """
                SELECT id, name, email, role, status, workspace_instance_id,
                       workspace_command_id, workspace_status, workspace_error
                FROM employees
                WHERE id = %s
                FOR UPDATE
                """,
                (employee_id,)
            ).fetchone()

            if employee is None:
                raise HTTPException(
                    status_code=404,
                    detail="Employee not found"
                )

            if (
                    employee["status"] != "Inactive"
                    and employee["workspace_status"] not in (
                    "completed",
                    "failed",
                    "not_requested"
            )
            ):
                instance_id = employee["workspace_instance_id"]
                command_id = employee["workspace_command_id"]

                if instance_id and not command_id:
                    ec2 = boto3.client(
                        "ec2",
                        region_name=os.getenv("AWS_REGION", "eu-central-1")
                    )

                    response = ec2.describe_instances(
                        InstanceIds=[instance_id]
                    )

                    instance = response["Reservations"][0]["Instances"][0]
                    state = instance["State"]["Name"]

                    if state == "running":
                        try:
                            command_id = dispatch_workspace_install(
                                employee["role"],
                                instance_id=instance_id
                            )
                        except ClientError as exc:
                            code = exc.response.get("Error", {}).get("Code", "")

                            if code not in (
                                "InvalidInstanceId",
                                "TargetNotConnected"
                            ):
                                raise

                            logger.info(
                                "Workspace %s not ready for SSM (%s)",
                                instance_id,
                                code
                            )

                        if command_id:
                            employee = conn.execute(
                                """
                                UPDATE employees
                                SET workspace_command_id = %s,
                                    workspace_status = 'submitted',
                                    workspace_error = NULL,
                                    workspace_updated_at = NOW()
                                WHERE id = %s
                                RETURNING id, name, email, role, status,
                                          workspace_instance_id,
                                          workspace_command_id,
                                          workspace_status,
                                          workspace_error
                                """,
                                (command_id, employee_id)
                            ).fetchone()

                elif command_id:
                    result = gate_workspace_install_result(
                        get_workspace_install_status(
                            command_id,
                            instance_id=instance_id
                        ),
                        instance_id
                    )

                    if (
                            result["status"] != employee["workspace_status"]
                            or result["error"] != employee["workspace_error"]
                    ):
                        employee = conn.execute(
                            """
                            UPDATE employees
                            SET workspace_status = %s,
                                workspace_error = %s,
                                status = CASE
                                    WHEN %s = 'completed' AND status = 'Pending'
                                    THEN 'Active'
                                    ELSE status
                                END,
                                workspace_updated_at = NOW()
                            WHERE id = %s
                            RETURNING id, name, email, role, status,
                                      workspace_instance_id,
                                      workspace_command_id,
                                      workspace_status,
                                      workspace_error
                            """,
                            (
                                result["status"],
                                result["error"],
                                result["status"],
                                employee_id
                            )
                        ).fetchone()
            if (
                    employee["status"] == "Inactive"
                    and employee["workspace_status"] == "terminating"
                    and employee["workspace_instance_id"]
            ):
                ec2 = boto3.client(
                    "ec2",
                    region_name=os.getenv("AWS_REGION", "eu-central-1")
                )

                response = ec2.describe_instances(
                    InstanceIds=[employee["workspace_instance_id"]]
                )

                instances = [
                    instance
                    for reservation in response.get("Reservations", [])
                    for instance in reservation.get("Instances", [])
                ]

                if (
                        instances
                        and instances[0]["State"]["Name"] == "terminated"
                ):
                    employee = conn.execute(
                        """
                        UPDATE employees
                        SET workspace_status = 'terminated',
                            workspace_error = NULL,
                            workspace_updated_at = NOW()
                        WHERE id = %s
                          AND workspace_instance_id = %s
                        RETURNING *
                        """,
                        (
                            employee_id,
                            employee["workspace_instance_id"]
                        )
                    ).fetchone()


                    # Only send an invitation after workspace provisioning
            # and the Windows security baseline have completed.
            email_delivery = {"status": "pending_workspace"}

            if (
                    employee["status"] != "Inactive"
                    and employee["workspace_status"] == "completed"
            ):
                try:
                    users = find_user(employee["email"])

                    if len(users) != 1:
                        raise ValueError(
                            "Employee account not found or ambiguous"
                        )

                    if users[0].get("enabled"):
                        email_delivery = {
                            "status": "already_enabled"
                        }
                    else:
                        email_delivery = deliver_employee_invitation(
                            username=employee["email"],
                            name=employee["name"]
                        )

                except (
                        BotoCoreError,
                        ClientError,
                        httpx.HTTPError,
                        RuntimeError,
                        ValueError
                ):
                    logger.exception(
                        "Onboarding email failed for employee %s",
                        employee_id
                    )

                    email_delivery = {
                        "status": "failed",
                        "error": "Onboarding invitation could not be sent"
                    }

            return {
                "employee_id": employee_id,
                "status": employee["status"],
                "workspace_instance_id": employee["workspace_instance_id"],
                "workspace_command_id": employee["workspace_command_id"],
                "workspace_status": employee["workspace_status"],
                "workspace_error": employee["workspace_error"],
                "email_delivery": email_delivery
            }

    except (
            BotoCoreError,
            ClientError,
            KeyError,
            ValueError
    ) as exc:
        logger.exception(
            "Workspace status check failed for employee %s",
            employee_id
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to update workspace status"
        ) from exc


def deliver_employee_invitation(username, name):
    users = find_user(username)

    if len(users) != 1:
        raise ValueError("Employee account not found")

    if users[0].get("enabled"):
        raise ValueError("Employee account already enabled")

    password = generate_temporary_password()

    set_temporary_password(username, password)

    message_id = send_onboarding_email(
        email=username,
        name=name,
        password=password
    )

    set_user_enabled(username, True)

    return {
        "status": "sent",
        "message_id": message_id
    }

@app.get("/employee/me")
def get_my_employee_details(
        claims: dict = Depends(require_employee)
):
    username = claims["preferred_username"].strip().lower()

    with get_connection() as conn:
        employee = conn.execute(
            """
            SELECT
                id,
                name,
                email,
                department,
                role,
                status,
                workspace_status
            FROM employees
            WHERE LOWER(email) = %s
              AND status <> 'Inactive'
            """,
            (username,)
        ).fetchone()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee

@app.post("/employees", status_code=201)
def create_employee(
        employee: EmployeeCreate,
        _claims: dict = Depends(require_hr)
):
    parts = employee.name.strip().split(maxsplit=1)

    if not parts:
        raise HTTPException(
            status_code=422,
            detail="Employee name is required"
        )

    first_name = parts[0]
    last_name = parts[1] if len(parts) > 1 else ""

    group_name = (
        "IT-Support"
        if employee.role == "IT Support"
        else "Finance"
    )

    username = str(employee.email).lower()

    try:
        with get_connection() as conn:
            new_employee = conn.execute(
                """
                INSERT INTO employees
                    (name, email, department, role)
                VALUES (%s, %s, %s, %s)
                RETURNING *
                """,
                (
                    employee.name,
                    username,
                    employee.department,
                    employee.role
                )
            ).fetchone()

            onboard_identity(
                username=username,
                email=username,
                first_name=first_name,
                last_name=last_name,
                group_name=group_name
            )

        email_delivery = {"status": "pending_workspace"}

        try:
            instance_id = create_employee_workspace(
                workspace_key=f"employee-{new_employee['id']}",
                role=employee.role,
                dry_run=False
            )

        except (
                BotoCoreError,
                ClientError,
                KeyError,
                ValueError
        ) as exc:
            logger.exception(
                "Workspace launch failed for employee %s",
                new_employee["id"]
            )

            with get_connection() as conn:
                new_employee = conn.execute(
                    """
                    UPDATE employees
                    SET workspace_status = 'failed',
                        workspace_error = %s,
                        workspace_updated_at = NOW()
                    WHERE id = %s
                    RETURNING *
                    """,
                    (
                        str(exc)[:1000],
                        new_employee["id"]
                    )
                ).fetchone()

            return {
                **new_employee,
                "email_delivery": email_delivery,
                "workspace_provisioning": {
                    "status": "failed",
                    "instance_id": None,
                    "command_id": None
                }
            }

        with get_connection() as conn:
            new_employee = conn.execute(
                """
                UPDATE employees
                SET workspace_instance_id = %s,
                    workspace_status = 'starting',
                    workspace_command_id = NULL,
                    workspace_error = NULL,
                    workspace_updated_at = NOW()
                WHERE id = %s
                RETURNING *
                """,
                (
                    instance_id,
                    new_employee["id"]
                )
            ).fetchone()

        return {
            **new_employee,
            "email_delivery": email_delivery,
            "workspace_provisioning": {
                "status": "starting",
                "instance_id": instance_id,
                "command_id": None
            }
        }

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Employee email already exists"
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Keycloak provisioning failed"
        )





def cleanup_employee_workspace(employee_id: int) -> dict:
    with get_connection() as conn:
        employee = conn.execute(
            """
            SELECT status, workspace_instance_id, workspace_status
            FROM employees
            WHERE id = %s
            """,
            (employee_id,)
        ).fetchone()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    if employee["status"] != "Inactive":
        raise HTTPException(
            status_code=409,
            detail="Employee must be inactive before cleanup"
        )

    instance_id = employee["workspace_instance_id"]

    if not instance_id:
        return {
            "instance_id": None,
            "status": "not_applicable",
            "error": None
        }

    if employee["workspace_status"] == "terminated":
        return {
            "instance_id": instance_id,
            "status": "terminated",
            "error": None
        }

    try:
        result = terminate_employee_workspace(
            instance_id=instance_id,
            workspace_key=f"employee-{employee_id}",
            dry_run=False
        )

        cleanup_status = result["status"]
        cleanup_error = None

    except (BotoCoreError, ClientError, ValueError, KeyError) as exc:
        logger.exception(
            "Workspace termination failed for employee %s",
            employee_id
        )

        cleanup_status = "termination_failed"
        cleanup_error = str(exc)[:1000]

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE employees
            SET workspace_status = %s,
                workspace_error = %s,
                workspace_updated_at = NOW()
            WHERE id = %s
              AND status = 'Inactive'
              AND workspace_instance_id = %s
            """,
            (
                cleanup_status,
                cleanup_error,
                employee_id,
                instance_id
            )
        )

    return {
        "instance_id": instance_id,
        "status": cleanup_status,
        "error": cleanup_error
    }

def send_offboarding_email(email: str, name: str) -> str:
    sender = os.getenv("SES_FROM_EMAIL")
    if not sender:
        raise RuntimeError("SES_FROM_EMAIL is not configured")

    ses = boto3.client(
        "sesv2",
        region_name=os.getenv("AWS_REGION", "eu-central-1")
    )

    response = ses.send_email(
        FromEmailAddress=f"InnovaTech HR <{sender}>",
        Destination={"ToAddresses": [email]},
        Content={
            "Simple": {
                "Subject": {
                    "Data": "InnovaTech - Account Deactivation Confirmation"
                },
                "Body": {
                    "Text": {
                        "Data": (
                            f"Hello {name},\n\n"
                            "This email confirms that your InnovaTech "
                            "employee account has been deactivated.\n\n"
                            "You can no longer use this account to access "
                            "company services.\n\n"
                            "If this change was unexpected, please contact "
                            "the HR team.\n\n"
                            "Best regards,\n"
                            "InnovaTech HR"
                        ),
                        "Charset": "UTF-8"
                    }
                }
            }
        }
    )

    return response["MessageId"]
@app.post("/employees/{employee_id}/workspace/cleanup")
def retry_workspace_cleanup(
        employee_id: int,
        _claims: dict = Depends(require_hr)
):
    return cleanup_employee_workspace(employee_id)

@app.post("/employees/{employee_id}/offboard")
def offboard_employee(
        employee_id: int,
        _claims: dict = Depends(require_hr)
):
    with get_connection() as conn:
        employee = conn.execute(
            """
            SELECT id, name, email, role, status
            FROM employees
            WHERE id = %s
            """,
            (employee_id,)
        ).fetchone()

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    if employee["status"] == "Inactive":
        raise HTTPException(
            status_code=409,
            detail="Employee already offboarded"
        )

    group_name = (
        "IT-Support"
        if employee["role"] == "IT Support"
        else "Finance"
    )

    try:
        result = offboard_identity(
            employee["email"].lower(),
            group_name
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Keycloak offboarding failed"
        )


    with get_connection() as conn:
        conn.execute(
            """
            UPDATE employees
            SET status = 'Inactive',
                workspace_status = CASE
                    WHEN workspace_instance_id IS NOT NULL
                    THEN 'cleanup_pending'
                    ELSE workspace_status
                END,
                workspace_updated_at = NOW()
            WHERE id = %s
            """,
            (employee_id,)
        )

    cleanup = cleanup_employee_workspace(employee_id)

    try:
        message_id = send_offboarding_email(
            employee["email"],
            employee["name"]
        )

        email_delivery = {
        "status": "sent",
        "message_id": message_id
        }
    except (
        BotoCoreError,
        ClientError,
        RuntimeError,
        ValueError,
        KeyError
    ):
        logger.exception(
        "Offboarding email failed for employee %s",
        employee_id
        )

        email_delivery = {
        "status": "failed"
        }

    return {
        "employee_id": employee_id,
        "status": "Inactive",
        "keycloak": result,
        "workspace_cleanup": cleanup,
        "email_delivery": email_delivery
    }

