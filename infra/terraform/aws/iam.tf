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

resource "aws_iam_role" "workspace_ssm" {
  name = "innovatech-cs3-workspace-ssm-role"

  assume_role_policy = data.aws_iam_policy_document.ec2_assume_role.json

  tags = {
    Name    = "innovatech-cs3-workspace-ssm-role"
    Project = "case-study-3"
  }
}

resource "aws_iam_role_policy_attachment" "workspace_ssm_core" {
  role       = aws_iam_role.workspace_ssm.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "workspace_ssm" {
  name = "innovatech-cs3-workspace-profile"
  role = aws_iam_role.workspace_ssm.name

  tags = {
    Project = "case-study-3"
  }
}


locals {
  workspace_role_folders = {
    finance    = "finance"
    it-support = "it-support"
  }
}

resource "aws_iam_role" "workspace_role" {
  for_each = local.workspace_role_folders

  name               = "innovatech-cs3-workspace-${each.key}-role"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume_role.json

  tags = {
    Name      = "innovatech-cs3-workspace-${each.key}-role"
    Project   = "case-study-3"
    ManagedBy = "terraform"
  }
}

resource "aws_iam_role_policy_attachment" "workspace_role_ssm_core" {
  for_each = local.workspace_role_folders

  role       = aws_iam_role.workspace_role[each.key].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_instance_profile" "workspace_role" {
  for_each = local.workspace_role_folders

  name = "innovatech-cs3-workspace-${each.key}-profile"
  role = aws_iam_role.workspace_role[each.key].name

  tags = {
    Project   = "case-study-3"
    ManagedBy = "terraform"
  }
}

resource "aws_iam_role_policy" "workspace_role_packages_read" {
  for_each = local.workspace_role_folders

  name = "innovatech-cs3-${each.key}-packages-read"
  role = aws_iam_role.workspace_role[each.key].name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = aws_s3_bucket.workspace_packages.arn

        Condition = {
          StringLike = {
            "s3:prefix" = [
              "packages/${each.value}/",
              "packages/${each.value}/*"
            ]
          }
        }
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "${aws_s3_bucket.workspace_packages.arn}/packages/${each.value}/*"
      }
    ]
  })
}

output "workspace_role_instance_profiles" {
  value = {
    for role, profile in aws_iam_instance_profile.workspace_role :
    role => profile.name
  }
}
