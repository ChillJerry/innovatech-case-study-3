
variable "deploy_rds" {
  description = "Whether to deploy the PostgreSQL RDS instance"
  type        = bool
  default     = false
}

resource "aws_db_instance" "postgres" {
  count = var.deploy_rds ? 1 : 0

  identifier = "innovatech-cs3-postgres"

  engine         = "postgres"
  instance_class = "db.t4g.micro"

  allocated_storage = 20
  storage_type      = "gp3"
  storage_encrypted = true

  db_name  = "innovatechhr"
  username = "hradmin"

  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.postgres.name
  vpc_security_group_ids = [aws_security_group.database.id]

  publicly_accessible = false
  multi_az            = false

  backup_retention_period    = 7
  auto_minor_version_upgrade = true

  performance_insights_enabled = false
  monitoring_interval          = 0

  deletion_protection = true
  skip_final_snapshot = true

  tags = {
    Name    = "innovatech-cs3-postgres"
    Project = "case-study-3"
  }
}
