import os
import secrets
import string

import boto3


def generate_temporary_password():
    alphabet = string.ascii_letters + string.digits + "!@#%_-"

    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(24))
        if (any(c.isupper() for c in password)
                and any(c.islower() for c in password)
                and any(c.isdigit() for c in password)
                and any(c in "!@#%_-" for c in password)):
            return password


def send_onboarding_email(email, name, password):
    sender = os.environ["SES_FROM_EMAIL"]
    portal_url = os.environ["EMPLOYEE_PORTAL_URL"]

    if not portal_url.startswith("https://"):
        raise ValueError("Employee portal must use HTTPS")

    body = f"""Hello {name},

Welcome to InnovaTech Solutions!

Your employee account has been created.

Username: {email}
Temporary Password: {password}

Activate your account and sign in here:
{portal_url}

On your first login, you will be required to set a new password.

After signing in, you can view your employee details,
assigned role, applications, and workspace status.

Best regards,
InnovaTech HR
"""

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
                    "Data": "Welcome to InnovaTech - Activate Your Account"
                },
                "Body": {
                    "Text": {"Data": body}
                }
            }
        }
    )

    return response["MessageId"]
