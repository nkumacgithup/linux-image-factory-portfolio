from pathlib import Path
import runpy

validate = runpy.run_path(str(Path(__file__).with_name("validate.py")))["validate"]
for platform in ["aws", "proxmox"]:
    assert len(validate('{"hosts":{"demo":{"platform":"' + platform + '"}}}')) == 1

for raw in [
    '{"hosts":{}}',
    '{"hosts":{"db":{"platform":"aws"},"db":{"platform":"proxmox"}}}',
    '{"hosts":{"db":{"platform":"aws"},"api":{"platform":"aws"}}}',
    '{"hosts":{"db":{"platform":"proxmox"},"api":{"platform":"proxmox"}}}',
    '{"hosts":{"db":{"platform":"aws","size":"large"}}}',
    '{"hosts":{"bad name":{"platform":"aws"}}}',
    '{"hosts":{"db":{"platform":"aws"},"api":{"platform":"proxmox"},"web":{"platform":"aws"}}}',
]:
    try:
        validate(raw)
    except ValueError:
        continue
    raise AssertionError("Invalid request accepted")
print("Request validation tests passed")
