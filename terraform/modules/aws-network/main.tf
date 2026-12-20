terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 6.0, < 7.0"
    }
  }
}

variable "name" {
  type = string
}

variable "availability_zone" {
  type = string
}

variable "tags" {
  type    = map(string)
  default = {}
}

variable "cidr" {
  type = string
  validation {
    condition = try(
      cidrhost(var.cidr, 0) == split("/", var.cidr)[0] &&
      endswith(var.cidr, "/20") &&
      can(cidrnetmask(var.cidr)) &&
      can(regex("^(10[.]|172[.](1[6-9]|2[0-9]|3[01])[.]|192[.]168[.])", var.cidr)),
      false
    )
    error_message = "Use an aligned RFC1918 IPv4 /20 network."
  }
}

resource "aws_vpc" "lab" {
  cidr_block           = var.cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = merge(var.tags, { Name = var.name })
}

resource "aws_default_security_group" "closed" {
  vpc_id = aws_vpc.lab.id
  tags   = merge(var.tags, { Name = "${var.name}-default-closed" })
}

resource "aws_internet_gateway" "lab" {
  vpc_id = aws_vpc.lab.id
  tags   = merge(var.tags, { Name = "${var.name}-igw" })
}

resource "aws_subnet" "lab" {
  for_each                = { public = 0, private = 1 }
  vpc_id                  = aws_vpc.lab.id
  availability_zone       = var.availability_zone
  cidr_block              = cidrsubnet(var.cidr, 4, each.value)
  map_public_ip_on_launch = false
  tags                    = merge(var.tags, { Name = "${var.name}-${each.key}" })
}

resource "aws_route_table" "lab" {
  for_each = aws_subnet.lab
  vpc_id   = aws_vpc.lab.id
  tags     = merge(var.tags, { Name = "${var.name}-${each.key}" })
}

resource "aws_route" "internet" {
  route_table_id         = aws_route_table.lab["public"].id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.lab.id
}

resource "aws_route_table_association" "lab" {
  for_each       = aws_subnet.lab
  subnet_id      = each.value.id
  route_table_id = aws_route_table.lab[each.key].id
}

resource "aws_security_group" "managed" {
  name        = "${var.name}-managed"
  description = "No inbound rules. Outbound HTTPS for managed instances."
  vpc_id      = aws_vpc.lab.id
  ingress     = []
  egress {
    protocol    = "tcp"
    from_port   = 443
    to_port     = 443
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = merge(var.tags, { Name = "${var.name}-managed" })
}

output "ids" {
  value = {
    vpc            = aws_vpc.lab.id
    subnets        = { for key, subnet in aws_subnet.lab : key => subnet.id }
    security_group = aws_security_group.managed.id
  }
}

output "private_route_table_id" {
  value = aws_route_table.lab["private"].id
}
