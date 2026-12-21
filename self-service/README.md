# Provision Request

Try the developer side of a hybrid infrastructure request. The demo uses synthetic names and produces a routing preview. It has no managed resources, remote backend, provider configuration or apply step.

## Submit a change

1. Fork the portfolio, create a branch and open [provision-request.tfvars.json](provision-request.tfvars.json) in VS Code.
2. Rename a host or remove one of the two entries. Keep at least one host. Names must start with a lowercase letter, end with a lowercase letter or digit, and contain 2–30 lowercase letters, digits or hyphens.
3. Commit the JSON file and open a pull request. Use only fictional names. Public pull requests and logs are visible to others.
4. Review the validation results and preview. A maintainer can merge an accepted change. Merging only updates the example.

| Sample host | Platform | Image format | Management path |
|---|---|---|---|
| demo-web | aws | RHEL 10 AMI | Systems Manager |
| demo-api | proxmox | RHEL 10 QCOW2 | SSH certificate |

Try setting both platforms to `aws`. Validation should reject the second AWS guest. Restore one to `proxmox` and rerun the checks. Credentials, image IDs, sizes and other extra request fields are rejected.

## Run locally

From the repository root, use Python 3.11+ and Terraform 1.12.2.

```bash
python3 -I self-service/validate.py
python3 -I self-service/test_request.py
terraform -chdir=self-service init -backend=false
terraform -chdir=self-service test -var-file=provision-request.tfvars.json
terraform -chdir=self-service plan -var-file=provision-request.tfvars.json
```

The Python validator catches duplicate JSON keys before Terraform reads the file. Terraform checks the submitted request plus four regression cases. The plan shows only an output named `preview`.

## How review works

[GitHub Actions](../.github/workflows/validate.yml) runs on pushes and pull requests. The Terraform preview runs inside a network-disabled container after the image is downloaded. A green check is evidence for a reviewer. Required approvals depend on repository rules.

The [GitLab CI example](../examples/gitlab-ci.yml) shows the equivalent jobs for a separate lab project. The [AWS](../terraform/aws/instance.tftest.hcl) and [Proxmox](../terraform/rhel/clone.tftest.hcl) module tests demonstrate provider-specific safeguards using mock providers. Those tests are separate from this request preview.
