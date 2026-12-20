variable "template_id" { type = number }
variable "template_name" { type = string }
variable "guest_name" { type = string }
variable "guest_id" { type = number }
variable "resolvers" { type = list(string) }
variable "node" { type = string }
variable "address" {
  type = string
  validation {
    condition     = can(cidrnetmask(var.address))
    error_message = "Supply the reserved IPv4 address with prefix length."
  }
}
variable "gateway" { type = string }
variable "ssh_public_key" {
  type = string
  validation {
    condition     = can(regex("^ssh-ed25519 [A-Za-z0-9+/]{68}$", var.ssh_public_key))
    error_message = "Use a public Ed25519 key without its comment."
  }
}

data "proxmox_vm" "golden" {
  node_name = var.node
  id        = var.template_id
  lifecycle {
    postcondition {
      condition     = self.template && self.name == var.template_name
      error_message = "Verify the selected template identity."
    }
  }
}

resource "proxmox_virtual_environment_vm" "rhel" {
  name       = var.guest_name
  node_name  = var.node
  vm_id      = var.guest_id
  started    = true
  protection = true
  clone {
    vm_id        = data.proxmox_vm.golden.id
    full         = true
    datastore_id = "local"
  }
  cpu {
    type  = "host"
    cores = 2
  }
  memory { dedicated = 4096 }
  initialization {
    interface    = "ide2"
    datastore_id = "local"
    upgrade      = false
    dns { servers = var.resolvers }
    ip_config {
      ipv4 {
        address = var.address
        gateway = var.gateway
      }
    }
    user_account {
      username = "cloud-user"
      keys     = [var.ssh_public_key]
    }
  }
  lifecycle {
    prevent_destroy = true
    precondition {
      condition     = try(cidrhost("${var.gateway}/${split("/", var.address)[1]}", 0) == cidrhost(var.address, 0) && !contains([var.gateway, cidrhost(var.address, 0), cidrhost(var.address, -1)], split("/", var.address)[0]) && !contains([cidrhost(var.address, 0), cidrhost(var.address, -1)], var.gateway), false)
      error_message = "Use distinct usable addresses in the same subnet."
    }
  }
}
