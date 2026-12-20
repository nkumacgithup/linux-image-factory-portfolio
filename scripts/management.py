"""Generate a private one-host management pack from OpenSCAP or a sanitized snapshot."""
import argparse
from collections import Counter
from datetime import datetime
from html import escape
import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET

PROFILE = "xccdf_org.ssgproject.content_profile_cis_server_l1"
LEVELS = ["high", "medium", "low", "unknown"]
RESULTS = "pass fail error unknown notchecked notapplicable notselected informational fixed".split()
# Codes are deliberately independent of host names, paths and scanner messages.
RULES = {
    "grub2_password": ("Boot security", "Protect GRUB editing and test emergency recovery."),
    "sshd_limit_user_access": ("Remote access", "Review SSH access lists and retain an emergency login."),
    "ensure_root_password_configured": ("Root access", "Review the root lock policy and emergency access."),
    "file_permission_user_init_files": ("User files", "Restrict permissions on shell startup files."),
    "ensure_journald_and_rsyslog_not_active_together": ("Logging policy", "Review duplicate logging and choose a supported design."),
    "service_systemd-journal-upload_enabled": ("Log forwarding", "Verify the approved remote log collection method."),
    "other": ("Other control", "Review the technical evidence with the security team."),
}


def require(condition):
    if not condition:
        raise SystemExit("Invalid or incomplete CIS Level 1 Server assessment.")


def extract(path):
    tests = ET.parse(path).findall(".//{*}TestResult")
    require(len(tests) == 1)
    t = tests[0]
    require(t.find("{*}profile").get("idref") == PROFILE)
    counts, failures = Counter(), []
    for item in t.findall("{*}rule-result"):
        result = item.findtext("{*}result")
        require(result in RESULTS)
        counts[result] += 1
        if result == "fail":
            code = item.get("idref", "").split("content_rule_")[-1]
            severity = item.get("severity")
            failures.append([code if code in RULES else "other",
                             severity if severity in LEVELS else "unknown"])
    return dict(profile=PROFILE, completed=t.get("end-time"),
                counts={key: counts[key] for key in RESULTS}, failures=failures)


def validate(data):
    require(data["profile"] == PROFILE)
    stamp = datetime.fromisoformat(data["completed"].replace("Z", "+00:00"))
    c = data["counts"]
    require(set(c) == set(RESULTS) and all(type(v) is int and 0 <= v <= 100000 for v in c.values()))
    total = c["pass"] + c["fail"]
    require(total and len(data["failures"]) == c["fail"])
    items = []
    for code, level in data["failures"]:
        require(code in RULES and level in LEVELS)
        items.append([code, level])
    items.sort(key=lambda x: (LEVELS.index(x[1]), x[0]))
    return dict(profile=PROFILE, completed=stamp.isoformat(), counts=c, failures=items,
                environment="Lab", hosts=1, pass_percent=round(100*c["pass"]/total, 2))


def report(d):
    scope = "Proxmox + AWS (2 hosts)" if d["hosts"] == 2 else "One host"
    c, items = d["counts"], d["failures"]
    date = d["completed"][:10]
    levels = Counter(level for _, level in items)
    sev = "   /   ".join(f"{levels[k]} {k if k != 'unknown' else 'unrated'}" for k in LEVELS)
    rate = f'{d["pass_percent"]:g}%'
    total = c["pass"] + c["fail"]
    pending = c["error"] + c["unknown"] + c["notchecked"]
    status = "Review required" if items or pending else "Assessment complete"
    action = ("Review failed controls and document fixes or approved exceptions before promotion."
              if items else "Review assessment coverage before deciding on promotion.")
    coverage = f'{c["notapplicable"]} not applicable   /   {c["notselected"]} not selected   /   {pending} incomplete'
    rows = [(level if level != "unknown" else "unrated", *RULES[code]) for code, level in items]
    htmlrows = "".join(f'<tr data-level="{s}"><td><b class="{s}">{s.title()}</b></td><td>{a}</td><td>{escape(b)}</td></tr>' for s,a,b in rows)
    buttons = "".join(f'<button aria-pressed="{str(k=="all").lower()}" data-filter="{k}">{k.title()}</button>' for k in ["all","high","medium","low","unrated"])
    html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RHEL 10 | CIS assessment | {date}</title>
<style>
*{{box-sizing:border-box}}body{{background:#eef3f5;color:#142f43;font:16px/1.5 system-ui;margin:0}}
main{{max-width:1050px;margin:auto;padding:4vw 3vw}}header,section{{padding:clamp(16px,3vw,36px);border-radius:16px}}
header{{background:#102e43;color:white;border-top:6px solid #24c5af}}section{{margin-top:18px;background:white}}
small{{font-weight:700;letter-spacing:.12em;color:#84e1d4}}h1,h2,p{{margin:.4em 0}}h1{{font-size:clamp(26px,4vw,42px)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;margin:24px 0}}
strong{{display:block;font-size:34px}}progress{{width:100%;accent-color:#23bba7}}
button{{cursor:pointer;padding:8px 15px;background:white;color:#12364e;border:1px solid #cedde4;border-radius:20px;margin:3px}}
button[aria-pressed=true]{{background:#12364e;color:white}}table{{width:100%;border-collapse:collapse;text-align:left;margin-top:14px}}
td,th{{border-bottom:1px solid #dde7eb;padding:12px 6px}}.high{{color:#ae2835}}.medium{{color:#935508}}
footer{{font-size:14px;color:#455e70;padding:20px 0}}.wrap{{overflow:auto}}@media print{{button{{display:none}}header{{color:#142f43}}tr[hidden]{{display:table-row}}}}
</style><main><header><small>LINUX IMAGE FACTORY &nbsp; / &nbsp; INTERNAL &nbsp; / &nbsp; LAB</small>
<h1>RHEL 10 security assessment</h1><p>CIS Level 1 Server &nbsp; / &nbsp; {date} &nbsp; / &nbsp; {scope}</p>
<div class="grid"><div><strong>{rate}</strong>Pass rate</div><div><strong>{c['pass']}</strong>Passed</div><div><strong>{c['fail']}</strong>Failed</div><div><strong>{c['error']}</strong>Scan errors</div></div>
<progress value="{c['pass']}" max="{total}" aria-label="Passed out of pass and fail results"></progress>
<p>{c['pass']} of {total} pass or fail results &nbsp; / &nbsp; {coverage}</p></header>
<section><h2>{status}</h2><p>{action}</p><p>{sev}</p></section>
<section><h2>Findings by severity</h2>{buttons}<p id="shown" aria-live="polite"></p>
<div class="wrap"><table><thead><tr><th>Severity</th><th>Area</th><th>Recommended action</th></tr></thead><tbody>{htmlrows}</tbody></table></div></section>
<footer>Source &middot; OpenSCAP on {d['completed']}. Severity comes from the scan. Unrated findings need triage.
The pass rate excludes all outcomes other than pass and fail. It does not establish CIS certification or production readiness.</footer></main>
<script>
const buttons=document.querySelectorAll('button'),rows=document.querySelectorAll('tbody tr');
function select(b){{let n=0; for(let r of rows){{r.hidden=b.dataset.filter!='all' && r.dataset.level!=b.dataset.filter;if(!r.hidden)n++}}
for(let el of buttons)el.setAttribute('aria-pressed',String(el==b));document.getElementById('shown').textContent=n+' of '+rows.length+' findings shown'}}
buttons.forEach(b=>b.onclick=()=>select(b));select(buttons[0]);
</script></html>"""
    return html, pdf(scope, date, rate, c, total, coverage, status, action, sev, rows)


def pdf(scope, date, rate, c, total, coverage, status, action, sev, rows):
    """One-page executive brief. Full findings stay in the dashboard."""
    navy, teal, gray, white = "0.06 0.18 0.26", "0.02 0.46 0.43", "0.28 0.37 0.44", "1 1 1"
    ops = []

    def rect(x, y, w, h, color):
        ops.append(f"{color} rg {x} {842-y-h} {w} {h} re f")

    def label(x, y, text, size=11, color=navy, bold=False):
        text = str(text).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        ops.append(f"BT {color} rg /F{2 if bold else 1} {size} Tf {x} {842-y} Td ({text}) Tj ET")

    rect(0, 0, 595, 148, navy)
    rect(0, 0, 595, 6, teal)
    label(36, 40, "LINUX IMAGE FACTORY     /     INTERNAL     /     LAB", 10, "0.5 0.91 0.84", True)
    label(36, 85, "RHEL 10 security assessment", 28, white, True)
    label(36, 118, f"CIS Level 1 Server    /    {date}    /    {scope}", 12, white)
    for i,(value, title) in enumerate([(rate,"PASS RATE"),(c["pass"],"PASSED"),(c["fail"],"FAILED"),(c["error"],"SCAN ERRORS")]):
        x = 36 + 133*i
        label(x, 196, value, 25, teal if i == 0 else navy, True)
        label(x, 216, title, 9, gray, True)
    rect(36, 234, 523, 7, "0.95 0.62 0.2")
    rect(36, 234, round(523*c["pass"]/total, 2), 7, teal)
    label(36, 263, f'{c["pass"]} of {total} pass or fail results   /   {coverage}', 10, gray)
    rect(36, 286, 523, 101, "0.93 0.96 0.97")
    rect(36, 286, 4, 101, teal)
    label(50, 313, status, 16, navy, True)
    label(50, 339, action, 11)
    label(50, 365, sev, 11, teal, True)
    label(36, 428, "Findings for review", 17, navy, True)
    label(36, 450, f"Showing {min(len(rows),6)} of {len(rows)} findings. See the interactive report for all controls that failed.", 10, gray)
    for x,title in [(36,"SEVERITY"),(111,"AREA"),(235,"RECOMMENDED ACTION")]:
        label(x, 481, title, 9, gray, True)
    for i,(s,a,b) in enumerate(rows[:6]):
        y = 493 + 36*i
        rect(36,y,523,0.6,"0.81 0.86 0.88")
        label(36,y+21,s.title(),10,{"high":"0.68 0.15 0.2","medium":"0.56 0.32 0.04"}.get(s,gray),True)
        label(111,y+21,a,10,navy,True)
        label(235,y+21,b,10)
    rect(36,732,523,1,teal)
    label(36,755,"Method",10,navy,True)
    label(36,774,"OpenSCAP supplied the severity ratings. Unrated findings need triage.",10,gray)
    label(36,790,"The pass rate includes only pass and fail results. It does not establish CIS certification.",10,gray)
    label(518,815,"1 / 1",9,gray)
    stream = "\n".join(ops).encode("ascii")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
               b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"]
    buf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for num,obj in enumerate(objects,1):
        offsets.append(len(buf))
        buf.extend(b"%d 0 obj\n" % num + obj + b"\nendobj\n")
    start = len(buf)
    buf.extend(b"xref\n0 7\n0000000000 65535 f \n")
    for offset in offsets:
        buf.extend(b"%010d 00000 n \n" % offset)
    buf.extend(b"trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start)
    return buf


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    d = validate(extract(args.source) if args.source.suffix == ".xml" else json.loads(args.source.read_text()))
    html, brief = report(d)
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    (args.output / "executive.pdf").write_bytes(brief)
    (args.output / "dashboard.html").write_text(html)
    (args.output / "summary.json").write_text(json.dumps(d, indent=2) + "\n")
    print("Created executive.pdf, dashboard.html and summary.json")
