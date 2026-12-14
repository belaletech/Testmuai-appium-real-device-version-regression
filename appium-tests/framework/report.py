"""Builds report.md and report.html for one run folder (results/<run>/)."""
import html
import json
import time
from collections import OrderedDict, defaultdict
from pathlib import Path

from framework.settings import MATRIX

ICON = OrderedDict([
    ("PASS", "✅ PASS"),
    ("FAIL", "❌ FAIL"),
    ("ERROR", "⚠️ ERROR"),
    ("FAIL (docs unclear)", "❔ FAIL (docs unclear)"),
    ("NOT SUPPORTED (virtual)", "➖ NOT SUPPORTED (virtual)"),
    ("SKIPPED", "⏭ SKIPPED"),
])
BUGS = ("FAIL", "ERROR")          # counted as failures / bugs
SECTION = {"real": "Real Devices", "virtual": "Virtual Devices", "local": "Local Emulator (test check only)"}


def _vkey(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (999,)


def _load(run_dir):
    tests = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((run_dir / "tests").glob("*.json"))]
    versions = {}
    for p in sorted((run_dir / "versions").glob("*.json")) if (run_dir / "versions").exists() else []:
        v = json.loads(p.read_text(encoding="utf-8"))
        versions[(v["device_type"], v["requested"])] = v
    return tests, versions


class Doc:
    """Writes the same content as Markdown and HTML."""

    def __init__(self):
        self.md, self.h = [], []

    def title(self, text, level=1):
        self.md.append("#" * level + " " + text + "\n")
        self.h.append("<h{0}>{1}</h{0}>".format(level, html.escape(text)))

    def para(self, text):
        self.md.append(text + "\n")
        self.h.append("<p>{}</p>".format(html.escape(text)))

    def bullets(self, items):
        self.md.append("\n".join("- " + i for i in items) + "\n")
        self.h.append("<ul>" + "".join("<li>{}</li>".format(html.escape(i)) for i in items) + "</ul>")

    def table(self, headers, rows):
        if not rows:
            self.para("(nothing to show)")
            return
        esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
        self.md.append("| " + " | ".join(esc(x) for x in headers) + " |")
        self.md.append("|" + "|".join("---" for _ in headers) + "|")
        for r in rows:
            self.md.append("| " + " | ".join(esc(x) for x in r) + " |")
        self.md.append("")

        def cls(v):
            s = str(v)
            for key, c in (("FAIL (docs", "unclear"), ("NOT SUPPORTED", "ns"), ("FAIL", "fail"),
                           ("ERROR", "err"), ("PASS", "pass"), ("SKIPPED", "skip")):
                if key in s:
                    return ' class="{}"'.format(c)
            return ""
        out = ["<table><thead><tr>" + "".join("<th>{}</th>".format(html.escape(str(x))) for x in headers)
               + "</tr></thead><tbody>"]
        for r in rows:
            out.append("<tr>" + "".join("<td{}>{}</td>".format(cls(x), html.escape(str(x))) for x in r) + "</tr>")
        out.append("</tbody></table>")
        self.h.append("".join(out))


def _counts(recs):
    c = defaultdict(int)
    for r in recs:
        c[r["status"]] += 1
    return c


def _section(doc, kind, tests, versions):
    recs = [t for t in tests if t["device_type"] == kind]
    if not recs:
        return
    doc.title(SECTION[kind], 2)
    vlist = sorted({t["appium_version"] for t in recs}, key=_vkey)
    device = recs[0]["device"]
    used = sorted({t["actual_device"] for t in recs if t.get("actual_device")})
    doc.para("Device asked (regex): {}. Appium versions run: {}.".format(device or "-", ", ".join(vlist)))
    if used:
        doc.para("Devices TestMu AI gave: {}.".format(", ".join(used)))

    doc.title("Appium and UiAutomator2 versions", 3)
    rows = []
    for v in vlist:
        info = versions.get((kind, v), {})
        c = _counts([t for t in recs if t["appium_version"] == v])
        ran = sum(c[s] for s in ("PASS", "FAIL", "ERROR", "FAIL (docs unclear)"))
        rows.append([v, info.get("appium_log") or "-", info.get("driver_doc") or "not in doc",
                     info.get("driver_log") or "-", "{}/{}".format(c["PASS"], ran),
                     c["FAIL"] + c["ERROR"], info.get("note", "")])
    doc.table(["Appium asked", "Appium in log", "UiAutomator2 (doc)", "UiAutomator2 (log)",
               "Passed", "Bugs", "Note"], rows)

    doc.title("Results by test", 3)
    by = {(t["test"], t["appium_version"]): t for t in recs}
    names = list(OrderedDict.fromkeys(t["test"] for t in sorted(recs, key=lambda t: (t["feature"], t["test"]))))
    feature = {t["test"]: t["feature"] for t in recs}
    rows = [[n, feature[n]] + [ICON.get(by[(n, v)]["status"], by[(n, v)]["status"]) if (n, v) in by else "-"
                                for v in vlist] for n in names]
    doc.table(["Test", "Feature"] + vlist, rows)

    problems = [t for t in recs if t["status"] in BUGS + ("FAIL (docs unclear)",)]
    doc.title("Failures", 3)
    if problems:
        doc.table(["Appium", "Test", "Status", "Device", "Session ID", "Message"],
                  [[t["appium_version"], t["test"], t["status"], t.get("actual_device") or "-",
                    t.get("session_id") or "-", t["message"]]
                   for t in sorted(problems, key=lambda t: (_vkey(t["appium_version"]), t["test"]))])
    else:
        doc.para("No failures.")


def _compare(doc, tests, versions):
    real = {t["appium_version"] for t in tests if t["device_type"] == "real"}
    virt = {t["appium_version"] for t in tests if t["device_type"] == "virtual"}
    common = sorted(real & virt, key=_vkey)
    if not common:
        return
    doc.title("Real vs Virtual (same Appium version)", 2)
    doc.para("Only versions run on both device types. NOT SUPPORTED (virtual) is not a difference.")
    rows = []
    for v in common:
        r = {t["test"]: t for t in tests if t["device_type"] == "real" and t["appium_version"] == v}
        vv = {t["test"]: t for t in tests if t["device_type"] == "virtual" and t["appium_version"] == v}

        def score(d):
            c = _counts(d.values())
            ran = sum(c[s] for s in ("PASS", "FAIL", "ERROR", "FAIL (docs unclear)"))
            return "{}/{}".format(c["PASS"], ran)
        diffs = []
        for name in sorted(set(r) | set(vv)):
            a = r.get(name, {}).get("status", "-")
            b = vv.get(name, {}).get("status", "-")
            if a != b and b != "NOT SUPPORTED (virtual)":
                diffs.append("{}: real {} / virtual {}".format(name, a, b))
        rows.append([v, score(r), score(vv),
                     versions.get(("real", v), {}).get("driver_log") or "-",
                     versions.get(("virtual", v), {}).get("driver_log") or "-",
                     "; ".join(diffs) or "same results"])
    doc.table(["Appium", "Real passed", "Virtual passed", "UiAutomator2 real", "UiAutomator2 virtual",
               "Differences"], rows)


CSS = """body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:32px;color:#111827;background:#F4F5FB}
h1{color:#312E81}h2{color:#4F46E5;border-bottom:2px solid #E5E7EB;padding-bottom:4px;margin-top:40px}
table{border-collapse:collapse;background:#fff;margin:8px 0 20px;font-size:13px}
th,td{border:1px solid #E5E7EB;padding:6px 10px;text-align:left;vertical-align:top}
th{background:#EEF2FF}td.pass{background:#ECFDF5}td.fail{background:#FEF2F2}td.err{background:#FFF7ED}
td.unclear{background:#FEFCE8}td.ns{background:#F1F5F9;color:#475569}td.skip{color:#6B7280}"""


def build(run_dir):
    run_dir = Path(run_dir)
    tests, versions = _load(run_dir)
    doc = Doc()
    doc.title("TestMu Feature Lab: Appium version regression on TestMu AI")
    doc.para("Run: {} | Report made: {}".format(run_dir.name, time.strftime("%Y-%m-%d %H:%M")))

    doc.title("Summary", 2)
    rows = []
    for kind in ("real", "virtual", "local"):
        recs = [t for t in tests if t["device_type"] == kind]
        if recs:
            c = _counts(recs)
            rows.append([SECTION[kind], len({t["appium_version"] for t in recs})] + [c[s] for s in ICON])
    doc.table(["Device type", "Versions"] + list(ICON), rows)
    doc.bullets([
        "PASS = test passed. FAIL = a bug: the docs say it should work and it did not.",
        "ERROR = the session or test setup broke (often the Appium version could not start). Counted as a bug.",
        "FAIL (docs unclear) = failed, but the TestMu AI docs do not say if the feature works on this device type. Not counted as a bug.",
        "NOT SUPPORTED (virtual) = docs say real devices only, so it was not run on emulators. Not a fail.",
        "SKIPPED = not run (for example LT_MEDIA_URL not set for image injection).",
    ])

    for kind in ("real", "virtual"):
        _section(doc, kind, tests, versions)
    _compare(doc, tests, versions)
    _section(doc, "local", tests, versions)

    doc.title("Sources", 2)
    doc.bullets(["Appium versions and driver table: https://www.testmuai.com/support/docs/supported-appium-versions/",
                 "Emulator caps: https://www.testmuai.com/support/docs/app-automation-on-emulators-simulators.md"]
                + ["{}: {}".format(k, v["source"]) for k, v in MATRIX["features"].items()
                   if isinstance(v, dict) and v.get("source")])

    (run_dir / "report.md").write_text("\n".join(doc.md), encoding="utf-8")
    (run_dir / "report.html").write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>TestMu Feature Lab report</title><style>{}</style>"
        "</head><body>{}</body></html>".format(CSS, "\n".join(doc.h)), encoding="utf-8")
    return "Report: {}\n        {}".format(run_dir / "report.md", run_dir / "report.html")
