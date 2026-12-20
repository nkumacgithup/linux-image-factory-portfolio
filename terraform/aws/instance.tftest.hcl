mock_provider "aws" {}
variables {
  ami_id            = format("ami-%017d", 1)
  security_group_id = "example-group"
  private_subnet_id = "example-subnet"
  profile_name      = "example-profile"
}
run "off" {
  command = plan
  assert {
    condition     = length(aws_instance.rhel) == 0
    error_message = "Guest must be opt-in."
  }
}
run "private" {
  command = plan
  variables { launch = true }
  assert {
    condition     = !aws_instance.rhel[0].associate_public_ip_address && aws_instance.rhel[0].metadata_options[0].http_tokens == "required" && aws_instance.rhel[0].root_block_device[0].encrypted && aws_instance.rhel[0].root_block_device[0].delete_on_termination
    error_message = "Private launch safeguards missing."
  }
}
