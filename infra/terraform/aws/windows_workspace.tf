variable "deploy_windows_demo" {
  type    = bool
  default = false
}

data "aws_ssm_parameter" "windows_2022_ami" {
  name = "/aws/service/ami-windows-latest/Windows_Server-2022-English-Full-Base"
}

resource "aws_instance" "windows_demo" {
  count = var.deploy_windows_demo ? 1 : 0

  ami                         = data.aws_ssm_parameter.windows_2022_ami.value
  instance_type               = "t3.medium"
  subnet_id                   = aws_subnet.workspace[0].id
  vpc_security_group_ids      = [aws_security_group.workspace.id]
  iam_instance_profile        = aws_iam_instance_profile.workspace_ssm.name
  associate_public_ip_address = false

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required"
  }

  root_block_device {
    encrypted             = true
    volume_type           = "gp3"
    volume_size           = 50
    delete_on_termination = true
  }

  tags = {
    Name      = "innovatech-cs3-windows-demo"
    Project   = "case-study-3"
    ManagedBy = "terraform"
  }
}
