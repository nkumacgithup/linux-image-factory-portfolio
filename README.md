# Linux Image Factory

A hybrid RHEL 10 infrastructure portfolio. The lab builds QCOW2 and AMI images from a shared baseline, provisions guests with Terraform and uses OpenSCAP to assess CIS Level 1 Server controls.

## Try a self-service request

[Edit the sample request](self-service/provision-request.tfvars.json) ? [Follow the walkthrough](self-service/README.md) ? [Review the Terraform tests](self-service/request.tftest.hcl)

A developer requests up to two RHEL 10 hosts through a pull request. The example accepts one AWS host and one Proxmox host. The developer chooses names and platforms. The platform team controls the image and management path.

```mermaid
flowchart LR
  R[Edit request] --> P[Open pull request]
  P --> V{Validate names and limits}
  V -->|Invalid| R
  V -->|Valid| T[Terraform preview and tests]
  T --> M[Maintainer reviews changes]
  M --> A[Merge records the request]
```

The public demo ends at a simulated preview. It has no provider credentials or deployment job. The separate private lab below demonstrates the live infrastructure lifecycle.

## How the private lab works

```mermaid
flowchart LR
  A[Reviewed blueprint] --> B[Red Hat Image Builder]
  B --> C[QCOW2 template]
  B --> D[Private AMI]
  C --> E[Proxmox VM]
  D --> F[Private EC2]
  E --> G[Ansible over SSH]
  F --> H[Ansible via Systems Manager]
  G --> I[OpenSCAP results]
  H --> I
  I --> J[HTML and PDF reports]
  H --> K[Approved AWS cleanup]
```

The integrated lab completed a clean AWS deployment and teardown while assessing an existing Proxmox VM. A previous combined assessment recorded 589 passes across 600 pass-or-fail evaluations (98.17%). This is a lab measurement, not a certification. Both guests contributed 300 evaluations.

I used AI to develop automation, diagnose failures and design regression tests. One example was a post-launch Terraform check that treated a missing volume tag map and an empty map as different. I verified the diff, narrowed the exception to that single field and tested that real tag, size and encryption changes still blocked approval.

## Explore the examples

| Path | What to review |
|---|---|
| [self-service](self-service/) | Editable request, policy checks and a Terraform preview without cloud resources |
| terraform/rhel | Protected full clone, explicit template identity and network checks |
| terraform/aws | Opt-in EC2 guest, encrypted root disk, IMDSv2 and no public IPv4 address |
| terraform/modules/aws-network | Standalone VPC module with separate route tables |
| ansible/cis.yml | One-guest assessment with a hostname check and temporary file cleanup |
| scripts | Sanitized reporting and synthetic regression tests |
| examples/gitlab-ci.yml | Offline report test job |

The examples omit live account mappings, inventory, credentials, role trust policies and deployment jobs. The private workflow uses short-lived Vault SSH certificates, GitLab OIDC, private AWS endpoints and separate manual approvals for creation and cleanup. The AWS example expects an existing private subnet, security group, instance profile and prepared image. It does not configure Systems Manager connectivity.

## Run without infrastructure credentials

Use Python 3.11 or later for the report tests. Terraform 1.12.2 or later in the 1.x series downloads the pinned providers on first initialization. Tests use mock providers and plan only.

```bash
python3 -I scripts/test-management.py
python3 -I scripts/test-fleet.py
terraform -chdir=terraform/rhel init -backend=false -lockfile=readonly
terraform -chdir=terraform/rhel test
terraform -chdir=terraform/aws init -backend=false -lockfile=readonly
terraform -chdir=terraform/aws test
```

Do not apply examples to a live environment without reviewing networking, access, storage, DNS and costs. Keep real reports, inventory, state and credentials outside this repository. The Ansible example needs an authorized single guest, expected_hostname and a private absolute report_dir. It evaluates policy without remediation.

See [Security](SECURITY.md) for the publication boundary.
