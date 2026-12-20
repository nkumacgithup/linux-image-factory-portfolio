"""Test report assembly without network or cloud credentials."""
import json
from pathlib import Path
import runpy
import tempfile

api = runpy.run_path(str(Path(__file__).with_name("fleet.py")))
m = api["management"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for folder, passed in [("phase1-report", 5), ("aws-report", 13)]:
        path = root / folder
        path.mkdir()
        counts = dict.fromkeys(m["RESULTS"], 0)
        counts.update({"pass": passed, "fail": 1})
        (path / "summary.json").write_text(json.dumps(dict(
            completed="2026-12-20T12:30:00Z", profile=m["PROFILE"], counts=counts,
            failures=[["other", "high"]], untrusted="omit-me")))
    api["combine"](root)
    out = root / "fleet-report"
    result = (out / "summary.json").read_text()
    assert "omit-me" not in result and json.loads(result)["pass_percent"] == 90
    assert "Platform results" in (out / "dashboard.html").read_text()
    assert b"Proxmox + AWS" in (out / "executive.pdf").read_bytes()
print("Fleet report checks passed")
