terraform {
  required_version = ">= 1.12, < 2.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}
variable "ami_id" {
  type = string
  validation {
    condition     = can(regex("^ami-[0-9a-f]{17}$", var.ami_id))
    error_message = "Supply an approved AMI."
  }
}
variable "private_subnet_id" { type = string }
variable "security_group_id" { type = string }
variable "profile_name" { type = string }
variable "launch" {
  type    = bool
  default = false
}
resource "aws_instance" "rhel" {
  count                       = var.launch ? 1 : 0
  ami                         = var.ami_id
  instance_type               = "t3.small"
  subnet_id                   = var.private_subnet_id
  vpc_security_group_ids      = [var.security_group_id]
  associate_public_ip_address = false
  iam_instance_profile        = var.profile_name


  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
    instance_metadata_tags      = "disabled"
  }

  credit_specification {
    cpu_credits = "standard"
  }

  root_block_device {
    encrypted             = true
    volume_type           = "gp3"
    volume_size           = 60
    delete_on_termination = true
  }

  tags = {
    Name        = "example-guest"
    Project     = "portfolio-example"
    Environment = "dev"
    ManagedBy   = "Terraform"
  }
}

output "test_instance_id" {
  value = one(aws_instance.rhel[*].id)
}
