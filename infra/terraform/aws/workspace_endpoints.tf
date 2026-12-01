variable "deploy_workspace_endpoints" {
  type    = bool
  default = false
}

resource "aws_security_group" "ssm_endpoints" {
  count = var.deploy_workspace_endpoints ? 1 : 0

  name        = "innovatech-cs3-ssm-endpoints-sg"
  description = "Private Systems Manager endpoints"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-ssm-endpoints-sg"
    Project = "case-study-3"
  }
}

resource "aws_vpc_security_group_ingress_rule" "ssm_endpoint_https" {
  count = var.deploy_workspace_endpoints ? 1 : 0

  security_group_id            = aws_security_group.ssm_endpoints[0].id
  referenced_security_group_id = aws_security_group.workspace.id

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}
resource "aws_vpc_security_group_ingress_rule" "ssm_endpoint_kubernetes_https" {
  count = var.deploy_workspace_endpoints ? 1 : 0

  security_group_id            = aws_security_group.ssm_endpoints[0].id
  referenced_security_group_id = aws_security_group.kubernetes.id

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
}

resource "aws_vpc_endpoint" "workspace_ssm" {
  for_each = var.deploy_workspace_endpoints ? toset([
    "ssm",
    "ssmmessages"
  ]) : toset([])

  vpc_id              = aws_vpc.main.id
  service_name        = "com.amazonaws.eu-central-1.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = [aws_subnet.workspace[0].id]
  security_group_ids  = [aws_security_group.ssm_endpoints[0].id]
  private_dns_enabled = true

  tags = {
    Name    = "innovatech-cs3-${each.key}"
    Project = "case-study-3"
  }
}
