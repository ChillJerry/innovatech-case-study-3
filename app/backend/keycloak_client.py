import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

KEYCLOAK_URL = os.getenv(
    "KEYCLOAK_INTERNAL_URL",
    os.environ["KEYCLOAK_URL"]
).rstrip("/")
KEYCLOAK_REALM = os.environ["KEYCLOAK_REALM"]
CLIENT_ID = os.environ["KEYCLOAK_CLIENT_ID"]
CLIENT_SECRET = os.environ["KEYCLOAK_CLIENT_SECRET"]


def get_access_token():
    response = httpx.post(
        f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/token",
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        timeout=10.0,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def find_user(username):
    response = httpx.get(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users",
        headers={"Authorization": f"Bearer {get_access_token()}"},
        params={"username": username, "exact": "true"},
        timeout=10.0,
    )
    response.raise_for_status()
    return response.json()


def create_user(username, email, first_name, last_name):
    response = httpx.post(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users",
        headers={"Authorization": f"Bearer {get_access_token()}"},
        json={
            "username": username,
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
            "enabled": False,
            "requiredActions": ["UPDATE_PASSWORD"],
        },
        timeout=10.0,
    )
    response.raise_for_status()
    return response.headers.get("Location", "").rsplit("/", 1)[-1]


def set_temporary_password(username, password):
    users = find_user(username)

    if len(users) != 1:
        raise ValueError("Employee not found")

    user_id = users[0]["id"]

    response = httpx.put(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users/{user_id}/reset-password",
        headers={
            "Authorization": f"Bearer {get_access_token()}"
        },
        json={
            "type": "password",
            "value": password,
            "temporary": True
        },
        timeout=10.0
    )

    response.raise_for_status()

def assign_group(username, group_name):
    if group_name not in ("Finance", "IT-Support"):
        raise ValueError("Unsupported employee group")

    users = find_user(username)
    if len(users) != 1:
        raise ValueError("Employee not found or username is ambiguous")

    headers = {"Authorization": f"Bearer {get_access_token()}"}
    base_url = f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}"

    response = httpx.get(
        f"{base_url}/groups",
        headers=headers,
        params={"search": group_name},
        timeout=10.0,
    )
    response.raise_for_status()

    groups = [g for g in response.json() if g["name"] == group_name]
    if len(groups) != 1:
        raise ValueError("Group not found or ambiguous")

    response = httpx.put(
        f"{base_url}/users/{users[0]['id']}/groups/{groups[0]['id']}",
        headers=headers,
        timeout=10.0,
    )
    response.raise_for_status()

    return f"{username} assigned to {group_name}"


def set_user_enabled(username, enabled):
    users = find_user(username)

    if len(users) != 1:
        raise ValueError("Employee not found or username is ambiguous")

    response = httpx.put(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users/{users[0]['id']}",
        headers={"Authorization": f"Bearer {get_access_token()}"},
        json={"enabled": enabled},
        timeout=10.0,
    )
    response.raise_for_status()

    return f"{username} {'enabled' if enabled else 'disabled'}"


def revoke_user_sessions(username):
    users = find_user(username)

    if len(users) != 1:
        raise ValueError("Employee not found or username is ambiguous")

    response = httpx.post(
        f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}/users/{users[0]['id']}/logout",
        headers={"Authorization": f"Bearer {get_access_token()}"},
        timeout=10.0,
    )
    response.raise_for_status()

    return f"{username} sessions revoked"



def offboard_identity(username, group_name):
    set_user_enabled(username, False)
    revoke_user_sessions(username)
    remove_group(username, group_name)

    return {
        "username": username,
        "status": "disabled",
        "sessions": "revocation_requested",
        "group_removed": group_name
    }


def remove_group(username, group_name):
    if group_name not in ("Finance", "IT-Support"):
        raise ValueError("Unsupported employee group")

    users = find_user(username)
    if len(users) != 1:
        raise ValueError("Employee not found or username is ambiguous")

    user_id = users[0]["id"]
    base_url = f"{KEYCLOAK_URL}/admin/realms/{KEYCLOAK_REALM}"
    headers = {"Authorization": f"Bearer {get_access_token()}"}

    response = httpx.get(
        f"{base_url}/users/{user_id}/groups",
        headers=headers,
        timeout=10.0,
    )
    response.raise_for_status()

    groups = [g for g in response.json() if g["name"] == group_name]

    if len(groups) != 1:
        raise ValueError("Employee is not assigned to the specified group")

    response = httpx.delete(
        f"{base_url}/users/{user_id}/groups/{groups[0]['id']}",
        headers=headers,
        timeout=10.0,
    )
    response.raise_for_status()

    return f"{username} removed from {group_name}"


def onboard_identity(username, email, first_name, last_name, group_name):
    if group_name not in ("Finance", "IT-Support"):
        raise ValueError("Unsupported employee group")

    if find_user(username):
        raise ValueError("Employee already exists")

    create_user(username, email, first_name, last_name)
    assign_group(username, group_name)

    return {
        "username": username,
        "group": group_name,
        "status": "pending_provisioning"
    }
