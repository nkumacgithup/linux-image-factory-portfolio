"""Combine two sanitized reports using the number of evaluated controls as weights."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import runpy

management = runpy.run_path(str(Path(__file__).with_name("management.py")))


def combine(root):
    hosts = {name: management["validate"](json.loads((root / folder / "summary.json").read_text()))
             for name, folder in [("Proxmox", "phase1-report"), ("AWS", "aws-report")]}
    data = management["validate"](dict(
        completed=datetime.now(timezone.utc).isoformat(), profile=management["PROFILE"],
        counts={k: sum(d["counts"][k] for d in hosts.values()) for k in management["RESULTS"]},
        failures=[item for d in hosts.values() for item in d["failures"]]))
    data.update(hosts=2, platforms=hosts)
    html, brief = management["report"](data)
    table = "<h2>Platform results</h2><table><tr><th>Platform</th><th>Pass</th><th>Fail</th><th>Pass rate</th></tr>"
    for name, d in hosts.items():
        c = d["counts"]
        table += f'<tr><td>{name}</td><td>{c["pass"]}</td><td>{c["fail"]}</td><td>{d["pass_percent"]}%</td></tr>'
    html = html.replace("</main>", table + "</table></main>")
    out = root / "fleet-report"
    out.mkdir()
    (out / "dashboard.html").write_text(html)
    (out / "executive.pdf").write_bytes(brief)
    (out / "summary.json").write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    os.umask(0o077)
    combine(Path(__file__).resolve().parents[1])
