# Security

This repository contains extracted portfolio examples. Keep it separate from the operational repository. Never merge private branches or attach deployment secrets, protected runners or cloud roles to this project.

Before sharing changes, inspect staged paths, run the synthetic tests and run `bash scripts/scan.sh` from a full Linux x86_64 clone. The script checks a pinned Gitleaks archive and scans the working tree and local Git history. Review findings manually. Do not post sensitive evidence in issues.

Use private vulnerability reporting when enabled. If a credential is exposed, revoke it and investigate its use before cleaning up history.
