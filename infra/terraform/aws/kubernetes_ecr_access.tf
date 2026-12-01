
resource "aws_iam_role_policy" "kubernetes_ecr_pull" {
  name = "innovatech-cs3-kubernetes-ecr-pull"
  role = "innovatech-cs3-workspace-ssm-role"

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid      = "ECRAuthentication"
        Effect   = "Allow"
        Action   = ["ecr:GetAuthorizationToken"]
        Resource = "*"
      },
      {
        Sid    = "PullHRImages"
        Effect = "Allow"

        Action = [
          "ecr:BatchCheckLayerAvailability",
          "ecr:BatchGetImage",
          "ecr:GetDownloadUrlForLayer"
        ]

        Resource = [
          "arn:aws:ecr:eu-central-1:898534748807:repository/innovatech-hr-frontend",
          "arn:aws:ecr:eu-central-1:898534748807:repository/innovatech-hr-backend"
        ]
      }
    ]
  })
}
