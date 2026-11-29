
# Case Study 3 – Requirements Analysis

## 1. Introduction

Innovatech Solutions is growing, and manually managing employee accounts and working environments is becoming time-consuming. This can lead to delays, incorrect permissions, and additional work for IT.

The goal is to automate onboarding and offboarding using an HR portal hosted in a self-managed Kubernetes cluster on AWS EC2. AWS will also provide the database infrastructure and virtual working environments, while Microsoft Entra ID will manage employee accounts.

I selected AWS as the main cloud provider because I already have experience with its services from previous case studies. Kubernetes will be configured using kubeadm rather than Amazon EKS, allowing me to gain more hands-on experience managing Kubernetes infrastructure.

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

The frontend and FastAPI backend will run as separate containers in a self-managed Kubernetes cluster hosted on AWS EC2. Kubernetes uses containerd as the container runtime and Flannel for Pod networking.

FastAPI will handle the requests, PostgreSQL will store employee information, and Python will automate the onboarding and offboarding processes.

Microsoft Entra ID will manage employee accounts, while AWS EC2, Systems Manager, and PowerShell will create Windows working environments and install applications based on employee roles.

The infrastructure will be managed using Terraform, allowing AWS resources such as networking, security groups, EC2 instances, and database infrastructure to be deployed consistently.

### 3.1 Automated Onboarding

1. HR submits an onboarding request through the portal.
2. FastAPI validates and stores the employee information in PostgreSQL.
3. Python automation creates the employee account in Microsoft Entra ID and assigns the appropriate permissions.
4. AWS EC2 provisions a Windows working environment.
5. Systems Manager and PowerShell install the applications required for the employee's role.
6. The system records the results and updates the request status.

### 3.2 Automated Offboarding

1. HR submits an offboarding request.
2. FastAPI checks the employee information.
3. Python automation disables the Entra ID account and removes its permissions.
4. Access to the employee's Windows EC2 working environment is disabled.
5. The working environment is decommissioned after any necessary data handling.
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
| FR-08 | Employee access must be removed during offboarding. | Python + Microsoft Graph API |
| FR-09 | HR can check request statuses. | HR Portal + PostgreSQL |
| FR-10 | Automation results and errors must be recorded. | PostgreSQL + CloudWatch |
| FR-11 | Working environments must have security configurations. | Systems Manager + PowerShell |
| FR-12 | Only authorized users can manage HR requests. | Entra ID + RBAC |

## 5. Non-Functional Requirements

| ID | Requirement | How to test |
|---|---|---|
| NFR-01 | Employee data must survive application restarts and redeployments. | Restart or redeploy the application and verify that employee records remain |
| NFR-02 | The database must not be publicly accessible. | Verify RDS configuration, security groups, and network restrictions |
| NFR-03 | Users and services must have limited permissions. | Test AWS IAM, Kubernetes RBAC, and application permissions |
| NFR-04 | Network communication between infrastructure components must be restricted. | Verify AWS Security Groups and test permitted and blocked connections |
| NFR-05 | Automation errors must be recorded. | Simulate an automation failure and check the recorded error |
| NFR-06 | Infrastructure must be reproducible. | Validate Terraform configuration and deployment |
| NFR-07 | Infrastructure and applications must be monitored. | Check CloudWatch logs and Grafana dashboards |
| NFR-08 | Cloud costs must be tracked. | Check AWS Budgets and Cost Explorer |
| NFR-09 | Credentials must be stored securely. | Verify secrets management and access permissions |

Kubernetes Pod-level network restrictions will also be considered as the project develops. The current cluster uses Flannel for Pod networking, but Flannel alone does not enforce Kubernetes NetworkPolicies. A compatible networking solution would be required to implement and test these policies.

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

During the initial development stage, PostgreSQL was installed locally and connected to the FastAPI backend. I verified that employee records could be created, retrieved, and retained after restarting the backend.

The final infrastructure will use Amazon RDS PostgreSQL in private AWS subnets. This will allow the database to remain independent of the Kubernetes application and preserve employee information when application containers are restarted or redeployed.

The RDS infrastructure has been prepared using Terraform but has not yet been deployed.

Additional tables may be added for tracking onboarding and offboarding requests, execution results, and automation errors.

## 7. Security Requirements

The system will follow Zero Trust and least-privilege principles.

- **Identity:** Microsoft Entra ID will handle employee authentication and account management.
- **RBAC:** AWS IAM, Kubernetes RBAC, and application-level roles will control access to infrastructure and application functionality.
- **Network security:** AWS Security Groups will restrict traffic between the Kubernetes EC2 instance, database, and Windows working environments. Additional Pod-level network restrictions may be introduced later.
- **Kubernetes security:** The Kubernetes cluster will use controlled administrative access and limited permissions for application workloads.
- **Private database:** Amazon RDS PostgreSQL will be deployed in private AWS subnets and only allow connections from authorized resources.
- **Secrets:** Database credentials and other sensitive information will be stored securely using AWS Secrets Manager or Kubernetes Secrets with appropriate access restrictions.
- **Endpoint security:** AWS Systems Manager and PowerShell will configure Windows EC2 environments and apply security policies.
- **Logging:** Important actions, permission changes, automation results, and failures will be recorded.
- **Data protection:** Employee information will be protected using encryption, limited access, and appropriate retention policies.

The Kubernetes EC2 instance currently runs in an AWS public subnet to provide internet connectivity for installation and updates. However, its security group does not allow inbound connections, and administrative access is performed through AWS Systems Manager Session Manager instead of exposing SSH.

## 8. Project Scope and Limitations

The project is a university prototype, so the goal is to demonstrate the main functionality rather than build a complete production system.

The implementation will include an HR portal, FastAPI backend, PostgreSQL database, automated employee lifecycle management, and Windows EC2 environments with role-based applications.

Two employee roles will be used for testing: **Finance and IT Support**.

The infrastructure will run entirely in AWS, with a self-managed Kubernetes cluster deployed on EC2. Terraform will be used to manage cloud infrastructure, while GitHub Actions will support testing and application deployment.

We will also implement basic security measures, monitoring, and cost tracking.

### 8.1 Phase 1 Implementation

During Phase 1, I completed the initial infrastructure and application foundation:

- Created the HR portal frontend and FastAPI backend.
- Implemented a local PostgreSQL database containing the required employee fields.
- Verified employee creation, retrieval, and database persistence after restarting the backend.
- Prepared Dockerfiles for the frontend and backend.
- Created AWS infrastructure using Terraform, including the VPC, subnets, security groups, and IAM configuration.
- Prepared the Amazon RDS PostgreSQL configuration in Terraform without deploying the database yet.
- Deployed an Ubuntu EC2 instance for Kubernetes.
- Installed and initialized Kubernetes v1.36.7 using kubeadm.
- Configured containerd, Flannel networking, and Kubernetes DNS.
- Verified that the Kubernetes control plane and node were running successfully.

The next phases will focus on deploying the HR application to Kubernetes, implementing employee lifecycle automation, provisioning Windows working environments, and completing monitoring and security testing.

### 8.2 Limitations

Since this is a university project, some production-level features will be simplified.

The Kubernetes environment currently consists of a single EC2 instance running both control-plane components and application workloads. This reduces costs and complexity but does not provide high availability.

Systems Manager will manage AWS EC2 environments, but it does not provide the same physical laptop management features as dedicated endpoint management platforms.

The project will focus on two employee roles rather than a complete organizational structure.

Fictional employee information will be used for testing to avoid working with real personal data.

## 9. Initial Testing Plan

| Test | Expected result |
|---|---|
| Submit onboarding request | Employee request created |
| Submit invalid information | Request rejected |
| Create employee account | Entra ID account created |
| Assign Finance role | Finance permissions and applications assigned |
| Assign IT Support role | IT permissions and applications assigned |
| Restart or redeploy application | Employee records remain |
| Verify Kubernetes cluster | Node and required system Pods running |
| Test database network access | Unauthorized connections rejected |
| Submit offboarding request | Account disabled and access removed |
| Test unauthorized access | Access denied |
| Simulate automation failure | Error recorded |
| Check monitoring | Logs and metrics visible |
| Check infrastructure deployment | Terraform validation and deployment succeed |

Testing will be carried out throughout the project. During Phase 1, I verified the local database connection and the initial Kubernetes infrastructure. The remaining application, automation, and security tests will be completed as the corresponding components are implemented.

## 10. Conclusion

The goal is to replace manual employee management with automated onboarding and offboarding.

The HR portal, Python automation, Microsoft Entra ID, and AWS services will work together to manage employee accounts, permissions, and working environments with less manual work and better security.

By using AWS as the single cloud provider and self-managed Kubernetes on EC2, the project will also provide practical experience with infrastructure automation, container orchestration, and cloud security.

The initial infrastructure and application foundation developed during Phase 1 will support the implementation of automated employee lifecycle management in the following phases.
