"""Validate the public example without cloud access."""
import json
from pathlib import Path
import re


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate JSON key")
    return dict(items)


def validate(raw):
    request = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(request, dict) or set(request) != {"hosts"}:
        raise ValueError("Expected only hosts")
    hosts = request["hosts"]
    if not isinstance(hosts, dict) or not 1 <= len(hosts) <= 2:
        raise ValueError("Expected one or two hosts")
    seen = set()
    for name, spec in hosts.items():
        if not re.fullmatch("[a-z][a-z0-9-]{0,28}[a-z0-9]", name):
            raise ValueError("Invalid hostname")
        if spec not in ({"platform": "aws"}, {"platform": "proxmox"}):
            raise ValueError("Choose aws or proxmox without extra settings")
        if spec["platform"] in seen:
            raise ValueError("Only one host per platform")
        seen.add(spec["platform"])
    return hosts


if __name__ == "__main__":
    for name, spec in validate(Path(__file__).with_name("provision-request.tfvars.json").read_text()).items():
        print(f"{name} -> {spec['platform']} (simulation)")
