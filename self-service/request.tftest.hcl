run "submitted_request" {
  command = plan
  assert {
    condition     = length(output.preview) == length(var.hosts) && alltrue([for name, spec in var.hosts : output.preview[name].platform == spec.platform])
    error_message = "Every requested host must appear on its selected platform."
  }
}

run "both_targets" {
  command = plan
  variables {
    hosts = { web = { platform = "aws" }, api = { platform = "proxmox" } }
  }
  assert {
    condition     = output.preview.web.access == "Systems Manager" && output.preview.api.access == "SSH certificate"
    error_message = "Unexpected management path."
  }
}

run "reject_same_platform" {
  command = plan
  variables {
    hosts = { web = { platform = "aws" }, api = { platform = "aws" } }
  }
  expect_failures = [var.hosts]
}

run "reject_extra_host" {
  command = plan
  variables {
    hosts = { web = { platform = "aws" }, api = { platform = "proxmox" }, db = { platform = "aws" } }
  }
  expect_failures = [var.hosts]
}

run "reject_override" {
  command = plan
  variables {
    hosts = { web = { platform = "aws", image = "unreviewed" } }
  }
  expect_failures = [var.hosts]
}
