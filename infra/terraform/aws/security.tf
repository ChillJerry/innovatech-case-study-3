
# Security group for Windows employee workspaces
resource "aws_security_group" "workspace" {
  name        = "innovatech-cs3-workspace-sg"
  description = "Security group for employee Windows workspaces"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-workspace-sg"
    Project = "case-study-3"
  }
}

# Outbound HTTPS for future SSM connectivity
resource "aws_vpc_security_group_egress_rule" "workspace_https" {
  security_group_id = aws_security_group.workspace.id

  ip_protocol = "tcp"
  from_port   = 443
  to_port     = 443
  cidr_ipv4   = "0.0.0.0/0"

  description = "Outbound HTTPS for management services"
}

# Security group for PostgreSQL RDS
resource "aws_security_group" "database" {
  name        = "innovatech-cs3-database-sg"
  description = "Security group for private PostgreSQL database"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-database-sg"
    Project = "case-study-3"
  }
}
