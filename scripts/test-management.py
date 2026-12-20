"""Use synthetic evidence only."""
from pathlib import Path
import runpy
import tempfile

api = runpy.run_path(str(Path(__file__).with_name("management.py")))
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp) / "results.xml"
    src.write_text(f"""<Benchmark xmlns="urn:test"><TestResult end-time="2026-01-01T01:02:03Z">
    <target>PRIVATE-MARKER</target><profile idref="{api['PROFILE']}"/>
    <rule-result idref="PRIVATE-MARKER" severity="high"><result>fail</result></rule-result>
    <rule-result><result>pass</result></rule-result>
    <rule-result><result>notapplicable</result></rule-result></TestResult></Benchmark>""")
    snapshot = api["validate"](api["extract"](src))
    assert snapshot["pass_percent"] == 50
    html, pdf = api["report"](snapshot)
    assert "PRIVATE-MARKER" not in html + str(pdf) + str(snapshot)
    assert pdf.startswith(b"%PDF-") and b"50%" in pdf and "50%" in html
    assert api["validate"](snapshot) == snapshot
    for bad in [dict(profile="other"), dict(failures=[]), dict(failures=[["unsafe", "high"]])]:
        try:
            api["validate"]({**snapshot, **bad})
        except SystemExit:
            continue
        raise AssertionError("Unsafe snapshot accepted")
print("Management report tests passed")
