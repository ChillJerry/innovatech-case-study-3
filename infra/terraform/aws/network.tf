
# Retrieve available AWS Availability Zones
data "aws_availability_zones" "available" {
  state = "available"
}

# Main VPC for Case Study 3
resource "aws_vpc" "main" {
  cidr_block           = "10.50.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {
    Name = "innovatech-cs3-vpc"
  }
}

# Private subnets for Windows EC2 workspaces
resource "aws_subnet" "workspace" {
  count = 2

  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 8, 10 + count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]

  map_public_ip_on_launch = false

  tags = {
    Name    = "innovatech-workspace-${count.index + 1}"
    Project = "case-study-3"
    Tier    = "workspace"
  }
}

# Private subnets for PostgreSQL RDS
resource "aws_subnet" "database" {
  count = 2

  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(aws_vpc.main.cidr_block, 8, 20 + count.index)
  availability_zone = data.aws_availability_zones.available.names[count.index]

  map_public_ip_on_launch = false

  tags = {
    Name    = "innovatech-database-${count.index + 1}"
    Project = "case-study-3"
    Tier    = "database"
  }
}

# Subnet group for future RDS PostgreSQL
resource "aws_db_subnet_group" "postgres" {
  name = "innovatech-cs3-db-subnets"

  subnet_ids = aws_subnet.database[*].id

  tags = {
    Name    = "innovatech-cs3-db-subnets"
    Project = "case-study-3"
  }
}
