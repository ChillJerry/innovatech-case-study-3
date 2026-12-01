
resource "aws_ebs_volume" "kubernetes_postgres" {
  availability_zone = "eu-central-1a"

  size      = 10
  type      = "gp3"
  encrypted = true

  tags = {
    Name    = "innovatech-cs3-postgres-data"
    Project = "case-study-3"
    Purpose = "kubernetes-postgresql"
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_volume_attachment" "kubernetes_postgres" {
  device_name = "/dev/sdf"

  volume_id   = aws_ebs_volume.kubernetes_postgres.id
  instance_id = aws_instance.kubernetes.id
}
