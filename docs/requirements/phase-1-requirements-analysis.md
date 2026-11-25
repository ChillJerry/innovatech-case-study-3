# Case Study 3 – Requirements Analysis

## 1. Introduction

Innovatech Solutions is growing, and manually managing employee accounts and working environments is becoming time-consuming. This can lead to delays, incorrect permissions, and additional work for IT.

The goal is to automate onboarding and offboarding using an HR portal hosted on Oracle Kubernetes Engine (OKE). AWS will handle the database and virtual working environments, while Microsoft Entra ID will manage employee accounts.

## 2. Current Situation

Since Innovatech is a fictional company, the current processes are assumed based on the business context.

### 2.1 Current Onboarding

1. HR collects the employee's details and sends them to IT.
2. IT creates the account and assigns permissions.
3. IT prepares the working environment and installs the required applications.
4. The employee receives access.

**Problems:** This takes time, requires manual work, and can lead to incorrect permissions or delays.

### 2.2 Current Offboarding

1. HR informs IT that an employee is leaving.
2. IT disables the account and removes permissions.
3. IT decommissions the employee's working environment.
4. HR receives confirmation.

**Problems:** Accounts might remain active longer than necessary, permissions may be missed, and tracking the process is difficult.

## 3. Proposed Solution

The solution will provide an HR portal where authorized employees can request onboarding and offboarding.

FastAPI will handle the requests, PostgreSQL will store employee information, and Python will automate the processes.

Microsoft Entra ID will manage employee accounts, while AWS EC2, Systems Manager, and PowerShell will create working environments and install applications based on employee roles.

### 3.1 Automated Onboarding

1. HR submits an onboarding request.
2. FastAPI validates and stores the employee information.
3. Python creates the employee account in Entra ID and assigns permissions.
4. AWS EC2 creates a Windows working environment.
5. Systems Manager and PowerShell install the applications required for the employee's role.
6. The system records the result and updates the request status.

### 3.2 Automated Offboarding

1. HR submits an offboarding request.
2. FastAPI checks the employee information.
3. Python disables the Entra ID account and removes permissions.
4. Access to the EC2 working environment is disabled.
5. The working environment is decommissioned.
6. The result is logged, and HR can see the final status.

## 4. Functional Requirements

| ID | Requirement | Solution |
|---|---|---|
| FR-01 | HR can submit onboarding requests. | HR Portal + FastAPI |
| FR-02 | Employee information must be stored. | PostgreSQL |
| FR-03 | Employee accounts must be created automatically. | Python + Entra ID |
| FR-04 | Permissions must depend on employee roles. | Entra ID + RBAC |
| FR-05 | Working environments must be created automatically. | AWS EC2 + Python |
| FR-06 | Applications must be installed based on roles. | Systems Manager + PowerShell |
| FR-07 | HR can submit offboarding requests. | HR Portal + FastAPI |
| FR-08 | Employee access must be removed during offboarding. | Python + Microsoft Graph |
| FR-09 | HR can check request statuses. | HR Portal + PostgreSQL |
| FR-10 | Automation results and errors must be recorded. | PostgreSQL + CloudWatch |
| FR-11 | Working environments must have security configurations. | Systems Manager + PowerShell |
| FR-12 | Only authorized users can manage HR requests. | Entra ID + RBAC |

## 5. Non-Functional Requirements

| ID | Requirement | How to test |
|---|---|---|
| NFR-01 | Employee data must survive redeployments. | Redeploy and check records |
| NFR-02 | The database must not be publicly accessible. | Test network restrictions |
| NFR-03 | Users and services must have limited permissions. | Test RBAC |
| NFR-04 | Kubernetes services must have network restrictions. | Test NetworkPolicies |
| NFR-05 | Automation errors must be recorded. | Simulate a failure |
| NFR-06 | Infrastructure must be reproducible. | Test Terraform deployment |
| NFR-07 | Infrastructure and applications must be monitored. | Check Grafana and CloudWatch |
| NFR-08 | Cloud costs must be tracked. | Check AWS and Oracle cost reports |
| NFR-09 | Credentials must be stored securely. | Check secrets configuration |

## 6. Database Requirements

PostgreSQL will store employee information and automation statuses.

The employee table will contain the fields required by the assignment:

| Field | Description |
|---|---|
| ID | Unique employee ID |
| Name | Employee name |
| Email | Employee email address |
| Department | Employee department |
| Status | Employee status |
| Role | Employee role |

We will first run PostgreSQL locally and later move it to Amazon RDS. Additional tables may be added for tracking onboarding and offboarding tasks.

## 7. Security Requirements

The system will follow Zero Trust and least-privilege principles.

- **Identity:** Microsoft Entra ID will handle authentication and employee accounts.
- **RBAC:** AWS IAM, Oracle IAM, Kubernetes RBAC, and application roles will control access.
- **Network security:** AWS Security Groups, Oracle network rules, and Kubernetes NetworkPolicies will restrict traffic.
- **Private database:** PostgreSQL will only be accessible through authorized connections.
- **Secrets:** Credentials will be stored securely instead of directly in the code.
- **Endpoint security:** Systems Manager and PowerShell will configure Windows EC2 environments.
- **Logging:** Important actions and failures will be recorded.

## 8. Project Scope and Limitations

The project is a university prototype, so the goal is to demonstrate the main functionality rather than build a complete production system.

The implementation will include an HR portal, FastAPI backend, PostgreSQL database, automated employee lifecycle management, and Windows EC2 environments with role-based applications.

Two employee roles will be used for testing: **Finance and IT Support**.

We will also implement basic security measures, monitoring, and cost tracking.

**Limitation:** Systems Manager will manage AWS EC2 environments, but it does not provide the same physical laptop management features as dedicated endpoint management platforms.

Fictional employee information will be used for testing.

## 9. Initial Testing Plan

| Test | Expected result |
|---|---|
| Submit onboarding request | Employee request created |
| Submit invalid information | Request rejected |
| Create employee account | Entra ID account created |
| Assign Finance role | Finance permissions and applications assigned |
| Assign IT Support role | IT permissions and applications assigned |
| Restart or redeploy application | Employee records remain |
| Submit offboarding request | Account disabled and access removed |
| Test unauthorized access | Access denied |
| Simulate automation failure | Error recorded |
| Check monitoring | Logs and metrics visible |

## 10. Conclusion

The goal is to replace manual employee management with automated onboarding and offboarding.

The HR portal, Python automation, Entra ID, and AWS services will work together to manage employee accounts, permissions, and working environments with less manual work and better security.