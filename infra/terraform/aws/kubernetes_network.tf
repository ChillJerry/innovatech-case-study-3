resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-igw"
    Project = "case-study-3"
  }
}

resource "aws_subnet" "kubernetes" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.50.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = {
    Name    = "innovatech-cs3-kubernetes-subnet"
    Project = "case-study-3"
    Tier    = "kubernetes"
  }
}

resource "aws_route_table" "kubernetes_public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = {
    Name    = "innovatech-cs3-kubernetes-rt"
    Project = "case-study-3"
  }
}

resource "aws_route_table_association" "kubernetes" {
  subnet_id      = aws_subnet.kubernetes.id
  route_table_id = aws_route_table.kubernetes_public.id
}

resource "aws_security_group" "kubernetes" {
  name        = "innovatech-cs3-kubernetes-sg"
  description = "Security group for self-managed Kubernetes"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name    = "innovatech-cs3-kubernetes-sg"
    Project = "case-study-3"
  }
}

resource "aws_vpc_security_group_egress_rule" "kubernetes_outbound" {
  security_group_id = aws_security_group.kubernetes.id
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}
