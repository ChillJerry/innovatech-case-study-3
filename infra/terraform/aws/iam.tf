
# Allow EC2 instances to assume this role
data "aws_iam_policy_document" "ec2_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

# IAM role for employee Windows workspaces
resource "aws_iam_role" "workspace_ssm" {
  name = "innovatech-cs3-workspace-ssm-role"

  assume_role_policy = data.aws_iam_policy_document.ec2_assume_role.json

  tags = {
    Name    = "innovatech-cs3-workspace-ssm-role"
    Project = "case-study-3"
  }
}

# Grant the minimum standard permissions needed
# for AWS Systems Manager core functionality
resource "aws_iam_role_policy_attachment" "workspace_ssm_core" {
  role       = aws_iam_role.workspace_ssm.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

# Instance profile to attach the role to EC2
resource "aws_iam_instance_profile" "workspace_ssm" {
  name = "innovatech-cs3-workspace-profile"
  role = aws_iam_role.workspace_ssm.name

  tags = {
    Project = "case-study-3"
  }
}
