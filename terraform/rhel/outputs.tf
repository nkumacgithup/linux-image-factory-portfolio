output "ansible_target" {
  description = "Inventory for the managed RHEL clone."
  sensitive   = true
  value = {
    vm_id   = proxmox_virtual_environment_vm.rhel.vm_id
    name    = proxmox_virtual_environment_vm.rhel.name
    address = var.address
  }
}
