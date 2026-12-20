mock_provider "proxmox" {}
variables {
  template_id    = 8100
  template_name  = "example-template"
  guest_name     = "example-guest"
  guest_id       = 8200
  resolvers      = ["192.0.2.53", "192.0.2.54"]
  node           = "example"
  address        = "192.0.2.20/24"
  gateway        = "192.0.2.1"
  ssh_public_key = "ssh-ed25519 ${strrev(format("%068d", 1))}"
}
run "clone_template" {
  command = plan
  override_data {
    target = data.proxmox_vm.golden
    values = { name = "example-template", template = true }
  }
  assert {
    condition     = toset(proxmox_virtual_environment_vm.rhel.initialization[0].dns[0].servers) == toset(["192.0.2.53", "192.0.2.54"])
    error_message = "Static cloud-init networking requires both lab DNS resolvers."
  }
  assert {
    condition     = proxmox_virtual_environment_vm.rhel.clone[0].full && proxmox_virtual_environment_vm.rhel.vm_id == 8200
    error_message = "Expected a full clone at 8200."
  }
}
run "reject_ordinary_vm" {
  command = plan
  override_data {
    target = data.proxmox_vm.golden
    values = { name = "example-template", template = false }
  }
  expect_failures = [data.proxmox_vm.golden]
}
