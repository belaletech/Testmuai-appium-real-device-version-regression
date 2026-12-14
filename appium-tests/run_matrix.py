"""
Run the TestMuFeatureLab feature tests across Appium versions on TestMu AI.

  python run_matrix.py --device-type real      # all real-device Appium versions
  python run_matrix.py --device-type virtual   # all emulator Appium versions
  python run_matrix.py --device-type both      # both, plus a real vs virtual table
  python run_matrix.py --device-type local     # your own emulator + local Appium (for checking tests)
  python run_matrix.py --platform ios --device-type real   # iOS app (QATestApp) on real iPhones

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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from framework import media
from framework.settings import MATRIX, ROOT, platform_matrix

APPS_FILE = ROOT / ".lt_apps.json"
DEFAULT_APK = ROOT.parent / "android-app" / "app" / "build" / "outputs" / "apk" / "debug" / "app-debug.apk"


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--platform", choices=["android", "ios"], default="android")
    p.add_argument("--device-type", choices=["real", "virtual", "both", "local"], default="both")
    p.add_argument("--versions", help="comma list, e.g. 2.0.0,2.1.3 (default: all from config/matrix.yaml)")
    p.add_argument("--no-media-upload", action="store_true",
                   help="do not upload the test media at the start; use the ids in .lt_apps.json")
    p.add_argument("-k", dest="keyword", help="pytest -k filter, e.g. \"login or toast\"")
    p.add_argument("--workers", type=int, default=5, help="tests at the same time inside one Appium version")
    p.add_argument("--parallel-versions", type=int, default=4,
                   help="Appium versions at the same time. Total sessions = workers x parallel-versions; "
                        "extra sessions wait in the TestMu AI queue")
    p.add_argument("--app-real", help="lt://APP... for real devices (default: env LT_APP_URL_REAL or .lt_apps.json)")
    p.add_argument("--app-virtual", help="lt://APP... for virtual devices (default: env LT_APP_URL_VIRTUAL or .lt_apps.json)")
    p.add_argument("--apk", default=str(DEFAULT_APK), help="APK path for --device-type local")
    p.add_argument("--run-name", help="folder name under results/ (default: timestamp)")
    p.add_argument("--list-devices", action="store_true", help="print TestMu AI Android devices and exit")
    p.add_argument("--report-only", metavar="RUN_DIR", help="rebuild the report for an old run and exit")
    return p.parse_args()


def app_url(kind, cli_value, platform="android"):
    if cli_value:
        return cli_value
    key = kind if platform == "android" else "{}_{}".format(platform, kind)     # ios_real
    env = os.environ.get("LT_APP_URL_" + key.upper())
    if env:
        return env
    if APPS_FILE.exists():
        return json.loads(APPS_FILE.read_text()).get(key, "")
    return ""


def run_pytest(env, keyword, workers, log_file, platform="android"):
    """Run pytest for one device type + version. Output goes to a log file (runs are parallel)."""
    cmd = [sys.executable, "-m", "pytest", "-q", "--tb=line", "-p", "no:warnings",
           "tests_ios" if platform == "ios" else "tests"]
    if keyword:
        cmd += ["-k", keyword]
    if workers > 1:
        cmd += ["-n", str(workers), "--dist", "load"]
    with open(log_file, "w", encoding="utf-8") as out:
        return subprocess.call(cmd, cwd=str(ROOT), env=env, stdout=out, stderr=subprocess.STDOUT)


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


def collect_versions(run_dir, kind, version, platform="android"):
    """Read the real Appium + UiAutomator2 versions from the Appium log of one session of this run."""
    from framework import lt_api

    info = {"device_type": kind, "requested": version, "appium_log": None, "driver_log": None,
            "driver_doc": platform_matrix(platform)["driver_from_doc"].get(version), "session_id": None, "note": ""}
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
            v = lt_api.versions_from_log(text, platform)
            info.update(session_id=sid, appium_log=v["appium"], driver_log=v["uiautomator2"], note="")
            if v["uiautomator2"]:
                break
        notes = []
        if info["driver_doc"] is None:
            notes.append("driver version not listed in doc")
        elif info["driver_log"] and info["driver_log"] != info["driver_doc"]:
            if kind == "virtual":
                notes.append("driver in log ({}) differs from doc table ({}); doc has no separate "
                             "virtual-device driver table".format(info["driver_log"], info["driver_doc"]))
            else:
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
    old_file = out / "{}_{}.json".format(kind, version)
    if old_file.exists() and not info["driver_log"]:
        old = json.loads(old_file.read_text())
        if old.get("driver_log"):
            return old  # keep the good versions from an earlier pass of this run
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

    jobs = []  # (kind, version, app)
    for kind in kinds:
        if kind == "local":
            app = str(Path(args.apk).resolve())
            if not Path(app).exists():
                sys.exit("APK not found: {} (build it in android-app first)".format(app))
            jobs.append((kind, "local", app))
            continue
        pm = platform_matrix(args.platform)
        if kind not in pm["devices"]:
            sys.exit("No {} devices set for {} in config/matrix.yaml".format(kind, args.platform))
        versions = args.versions.split(",") if args.versions else pm["appium_versions"][kind]
        unknown = [v for v in versions if v not in pm["appium_versions"][kind]]
        if unknown:
            print("WARNING: not in the TestMu AI {} list from the docs: {}".format(kind, unknown))
        app = app_url(kind, args.app_real if kind == "real" else args.app_virtual, args.platform)
        if not app:
            sys.exit("No {} app URL for {} devices. Run: python upload_app.py --platform {} --device-type {}".format(
                args.platform, kind, args.platform, kind))
        if not (os.environ.get("LT_USERNAME") and os.environ.get("LT_ACCESS_KEY")):
            sys.exit("Set LT_USERNAME and LT_ACCESS_KEY first (see README).")
        jobs += [(kind, v, app) for v in versions]

    logs = run_dir / "pytest-logs"
    logs.mkdir(exist_ok=True)

    # Injection / uploadMedia tests: upload the media first and use the new lt://MEDIA ids in this run.
    media_file = run_dir / "media_ids.json"
    if any(k != "local" for k, _, _ in jobs) and not args.no_media_upload:
        print("Uploading test media to TestMu AI (media API)...")
        try:
            media.upload_kit(media_file, kit=media.MEDIA_KIT_IOS if args.platform == "ios" else None)
        except Exception as e:
            print("  media upload failed ({}); falling back to the ids in .lt_apps.json".format(e))

    def run_one(kind, version, app):
        dev = platform_matrix(args.platform)["devices"][kind]
        env = dict(os.environ)
        env.update({
            "AFL_PLATFORM": args.platform,
            "AFL_DEVICE_TYPE": kind,
            "AFL_APPIUM_VERSION": version,
            "AFL_APP": app,
            "AFL_DEVICE_NAME": str(dev.get("deviceName", "")),
            "AFL_PLATFORM_VERSION": str(dev.get("platformVersion", "")),
            "AFL_BUILD": "{} {} {} Appium {}".format(
                "QATestApp iOS" if args.platform == "ios" else "TestMuFeatureLab", run_name, kind, version),
            "AFL_RESULTS_DIR": str(run_dir),
            "AFL_MEDIA_FILE": str(media_file) if media_file.exists() else "",
        })
        workers = 1 if kind == "local" else args.workers
        start = time.time()
        run_pytest(env, args.keyword, workers, logs / "{}_{}.log".format(kind, version), args.platform)
        info = collect_versions(run_dir, kind, version, args.platform)
        recs = [json.loads(f.read_text()) for f in (run_dir / "tests").glob("{}_{}_*.json".format(kind, version))]
        passed = sum(r["status"] == "PASS" for r in recs)
        bugs = sum(r["status"] in ("FAIL", "ERROR") for r in recs)
        return "{:7} Appium {:7} | {:>2} pass, {:>2} bugs, {:>2} tests | driver {} | {:.0f} min {}".format(
            kind, version, passed, bugs, len(recs), info["driver_log"] or "-", (time.time() - start) / 60,
            ("| " + info["note"]) if info["note"] else "")

    parallel = 1 if args.device_type == "local" else max(1, args.parallel_versions)
    print("Run {}: {} jobs, {} versions at a time x {} tests at a time".format(
        run_name, len(jobs), parallel, args.workers))
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        futures = {pool.submit(run_one, *j): j for j in jobs}
        for f in as_completed(futures):
            kind, version, _ = futures[f]
            try:
                print("  done: " + f.result(), flush=True)
            except Exception as e:
                print("  done: {} {} crashed: {}".format(kind, version, e), flush=True)

    print("\n" + report.build(run_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
