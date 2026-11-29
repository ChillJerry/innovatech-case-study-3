resource "aws_route_table" "workspace_private" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-workspace-private"
    Project = "case-study-3"
  }
}

resource "aws_route_table_association" "workspace_private" {
  count = length(aws_subnet.workspace)

  subnet_id      = aws_subnet.workspace[count.index].id
  route_table_id = aws_route_table.workspace_private.id
}

resource "aws_vpc_endpoint" "s3_packages" {
  vpc_id            = aws_vpc.main.id
  service_name      = "com.amazonaws.eu-central-1.s3"
  vpc_endpoint_type = "Gateway"

  route_table_ids = [
    aws_route_table.workspace_private.id
  ]

  tags = {
    Name    = "innovatech-cs3-s3-packages"
    Project = "case-study-3"
  }
}

data "aws_caller_identity" "workspace_packages" {}

resource "aws_s3_bucket" "workspace_packages" {
  bucket = "innovatech-cs3-workspace-packages-${data.aws_caller_identity.workspace_packages.account_id}-euc1"

  tags = {
    Name    = "innovatech-cs3-workspace-packages"
    Project = "case-study-3"
    Purpose = "workspace-software-repository"
  }
}

resource "aws_s3_bucket_public_access_block" "workspace_packages" {
  bucket = aws_s3_bucket.workspace_packages.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "workspace_packages" {
  bucket = aws_s3_bucket.workspace_packages.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_iam_role_policy" "workspace_packages_read" {
  name = "innovatech-cs3-workspace-packages-read"
  role = aws_iam_role.workspace_ssm.name

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = aws_s3_bucket.workspace_packages.arn

        Condition = {
          StringLike = {
            "s3:prefix" = ["packages/", "packages/*"]
          }
        }
      },
      {
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "${aws_s3_bucket.workspace_packages.arn}/packages/*"
      }
    ]
  })
}

output "workspace_packages_bucket_name" {
  value = aws_s3_bucket.workspace_packages.id
}
