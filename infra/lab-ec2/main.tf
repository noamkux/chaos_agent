# One EC2 instance that runs the same kind lab as a laptop (lab/up.sh), with its whole CPU for the lab.
# terraform apply brings it up, terraform destroy removes all of it. The state holds the private key:
# it stays on this machine (gitignored), never in the repository.

# Ubuntu 24.04 from Canonical, the newest image.
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}

resource "tls_private_key" "lab" {
  algorithm = "ED25519"
}

resource "aws_key_pair" "lab" {
  key_name   = "chaos-lab"
  public_key = tls_private_key.lab.public_key_openssh
}

resource "local_sensitive_file" "private_key" {
  filename        = pathexpand(var.private_key_path)
  content         = tls_private_key.lab.private_key_openssh
  file_permission = "0600"
}

resource "aws_security_group" "lab" {
  name        = "chaos-lab"
  description = "The chaos lab; SSH rules are added by allow-my-ip.sh"
  vpc_id      = aws_vpc.lab.id

  # No ingress here: allow-my-ip.sh owns the SSH rules, because the address changes between home
  # and college. A rule written here would be put back, and the script's removed, on every apply.

  egress {
    description = "Images, packages, the Anthropic API"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "lab" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.lab.id
  associate_public_ip_address = true
  key_name                    = aws_key_pair.lab.key_name
  vpc_security_group_ids      = [aws_security_group.lab.id]
  user_data                   = file("${path.module}/user-data.sh")

  root_block_device {
    volume_size = var.disk_gb
    volume_type = "gp3"
  }

  # IMDSv2 only: a pod on the host network cannot read the instance's credentials with a plain GET.
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  # A newer Ubuntu image or an edited user-data.sh would replace or restart a running lab on the next
  # apply; they take effect on the next fresh machine (destroy, then apply) instead.
  lifecycle {
    ignore_changes = [ami, user_data]
  }

  tags = { Name = "chaos-lab" }
}
