"""
Run the AppiumFeatureLab feature tests across Appium versions on TestMu AI.

  python run_matrix.py --device-type real      # all real-device Appium versions
  python run_matrix.py --device-type virtual   # all emulator Appium versions
  python run_matrix.py --device-type both      # both, plus a real vs virtual table
  python run_matrix.py --device-type local     # your own emulator + local Appium (for checking tests)

See README.md for all options.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from framework.settings import MATRIX, ROOT

APPS_FILE = ROOT / ".lt_apps.json"
DEFAULT_APK = ROOT.parent / "android-app" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--device-type", choices=["real", "virtual", "both", "local"], default="both")
    p.add_argument("--versions", help="comma list, e.g. 2.0.0,2.1.3 (default: all from config/matrix.yaml)")
    p.add_argument("-k", dest="keyword", help="pytest -k filter, e.g. \"login or toast\"")
    p.add_argument("--workers", type=int, default=1, help="parallel sessions per version (your TestMu AI plan limit)")
    p.add_argument("--app-real", help="lt://APP... for real devices (default: env LT_APP_URL_REAL or .lt_apps.json)")
    p.add_argument("--app-virtual", help="lt://APP... for virtual devices (default: env LT_APP_URL_VIRTUAL or .lt_apps.json)")
    p.add_argument("--apk", default=str(DEFAULT_APK), help="APK path for --device-type local")
    p.add_argument("--run-name", help="folder name under results/ (default: timestamp)")
    p.add_argument("--list-devices", action="store_true", help="print TestMu AI Android devices and exit")
    p.add_argument("--report-only", metavar="RUN_DIR", help="rebuild the report for an old run and exit")
    return p.parse_args()


def app_url(kind, cli_value):
    if cli_value:
        return cli_value
    env = os.environ.get("LT_APP_URL_" + kind.upper())
    if env:
        return env
    if APPS_FILE.exists():
        return json.loads(APPS_FILE.read_text()).get(kind, "")
    return ""


def run_pytest(env, keyword, workers):
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:warnings"]
    if keyword:
        cmd += ["-k", keyword]
    if workers > 1:
        cmd += ["-n", str(workers)]
    print("  $ " + " ".join(cmd))
    return subprocess.call(cmd, cwd=str(ROOT), env=env)


def local_versions():
    """Appium + UiAutomator2 versions of the local Appium install."""
    exe = shutil.which("appium") or "appium"
    try:
        appium = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
        drivers = subprocess.run([exe, "driver", "list", "--installed"], capture_output=True, text=True,
                                 timeout=120)
        m = re.search(r"uiautomator2@(\d+\.\d+\.\d+)", drivers.stdout + drivers.stderr)
        return {"appium": appium or None, "uiautomator2": m.group(1) if m else None}
    except Exception:
        return {"appium": None, "uiautomator2": None}


def collect_versions(run_dir, kind, version):
    """Read the real Appium + UiAutomator2 versions from the Appium log of one session of this run."""
    from framework import lt_api

    info = {"device_type": kind, "requested": version, "appium_log": None, "driver_log": None,
            "driver_doc": MATRIX["uiautomator2_driver_from_doc"].get(version), "session_id": None, "note": ""}
    if kind == "local":
        v = local_versions()
        info.update(appium_log=v["appium"], driver_log=v["uiautomator2"], driver_doc=None,
                    note="local Appium install")
    else:
        sessions = []
        for f in sorted((run_dir / "tests").glob("{}_{}_*.json".format(kind, version))):
            rec = json.loads(f.read_text())
            if rec.get("session_id"):
                sessions.append(rec["session_id"])
        for sid in sessions[:3]:
            try:
                text = lt_api.appium_log(sid)
            except Exception as e:
                info["note"] = "could not read Appium log: {}".format(type(e).__name__)
                continue
            logs = run_dir / "appium-logs"
            logs.mkdir(exist_ok=True)
            (logs / "{}_{}_{}.log".format(kind, version, sid)).write_text(text, encoding="utf-8")
            v = lt_api.versions_from_log(text)
            info.update(session_id=sid, appium_log=v["appium"], driver_log=v["uiautomator2"], note="")
            if v["uiautomator2"]:
                break
        notes = []
        if info["driver_doc"] is None:
            notes.append("driver version not listed in doc")
        elif info["driver_log"] and info["driver_log"] != info["driver_doc"]:
            notes.append("driver in log ({}) differs from doc ({})".format(info["driver_log"], info["driver_doc"]))
        if info["appium_log"] and info["appium_log"] != version:
            notes.append("Appium in log is {} (asked for {})".format(info["appium_log"], version))
        if not sessions:
            notes.append("no session started")
        elif not info["driver_log"]:
            notes.append("driver version not found in Appium log")
        info["note"] = "; ".join(n for n in [info["note"]] + notes if n)
    out = run_dir / "versions"
    out.mkdir(exist_ok=True)
    (out / "{}_{}.json".format(kind, version)).write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def main():
    args = parse_args()
    from framework import report

    if args.list_devices:
        from framework import lt_api
        print(json.dumps(lt_api.list_devices(), indent=2)[:20000])
        return 0
    if args.report_only:
        print(report.build(Path(args.report_only)))
        return 0

    kinds = ["real", "virtual"] if args.device_type == "both" else [args.device_type]
    run_name = args.run_name or time.strftime("%Y%m%d-%H%M%S")
    run_dir = ROOT / "results" / run_name
    (run_dir / "tests").mkdir(parents=True, exist_ok=True)

    for kind in kinds:
        if kind == "local":
            versions = ["local"]
            app = str(Path(args.apk).resolve())
            if not Path(app).exists():
                sys.exit("APK not found: {} (build it in android-app first)".format(app))
        else:
            versions = args.versions.split(",") if args.versions else MATRIX["appium_versions"][kind]
            unknown = [v for v in versions if v not in MATRIX["appium_versions"][kind]]
            if unknown:
                print("WARNING: not in the TestMu AI {} list from the docs: {}".format(kind, unknown))
            app = app_url(kind, args.app_real if kind == "real" else args.app_virtual)
            if not app:
                sys.exit("No app URL for {} devices. Run: python upload_app.py --device-type {}".format(kind, kind))
            if not (os.environ.get("LT_USERNAME") and os.environ.get("LT_ACCESS_KEY")):
                sys.exit("Set LT_USERNAME and LT_ACCESS_KEY first (see README).")

        dev = MATRIX["devices"][kind]
        for version in versions:
            print("\n=== {} devices | Appium {} ===".format(kind.upper(), version))
            env = dict(os.environ)
            env.update({
                "AFL_DEVICE_TYPE": kind,
                "AFL_APPIUM_VERSION": version,
                "AFL_APP": app,
                "AFL_DEVICE_NAME": str(dev.get("deviceName", "")),
                "AFL_PLATFORM_VERSION": str(dev.get("platformVersion", "")),
                "AFL_BUILD": "AppiumFeatureLab {} {} Appium {}".format(run_name, kind, version),
                "AFL_RESULTS_DIR": str(run_dir),
            })
            run_pytest(env, args.keyword, args.workers)
            info = collect_versions(run_dir, kind, version)
            print("  versions: Appium {} | UiAutomator2 {} {}".format(
                info["appium_log"], info["driver_log"], ("| " + info["note"]) if info["note"] else ""))

    print("\n" + report.build(run_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
