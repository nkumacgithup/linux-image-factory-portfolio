terraform {
  required_version = ">= 1.12.2, < 2.0"
}

# This root contains no resources, backend configuration or provider credentials.
variable "hosts" {
  type = map(map(string))
  validation {
    condition = (
      length(var.hosts) > 0 && length(var.hosts) <= 2 &&
      alltrue([for name, spec in var.hosts :
        can(regex("^[a-z][a-z0-9-]{0,28}[a-z0-9]$", name)) &&
        try(length(spec) == 1 && contains(["aws", "proxmox"], spec.platform), false)
      ]) &&
      length(distinct([for spec in var.hosts : try(spec.platform, "")])) == length(var.hosts)
    )
    error_message = "Request one or two uniquely named hosts, at most one per platform. Only platform is editable inside each host."
  }
}

output "preview" {
  description = "Simulated routing only. No infrastructure is created."
  value = { for name, spec in var.hosts : name => {
    platform = spec.platform
    image    = spec.platform == "aws" ? "RHEL 10 AMI" : "RHEL 10 QCOW2"
    access   = spec.platform == "aws" ? "Systems Manager" : "SSH certificate"
  } }
}
