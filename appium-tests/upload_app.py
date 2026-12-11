"""
Upload the AppiumFeatureLab APK to TestMu AI and save the app URLs to .lt_apps.json.

  python upload_app.py --device-type both
  python upload_app.py --device-type real --apk path\\to\\app-debug.apk
"""
import argparse
import json
import sys

from framework import lt_api
from run_matrix import APPS_FILE, DEFAULT_APK


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--device-type", choices=["real", "virtual", "both"], default="both")
    p.add_argument("--apk", default=str(DEFAULT_APK))
    p.add_argument("--name", default="AppiumFeatureLab")
    a = p.parse_args()

    saved = json.loads(APPS_FILE.read_text()) if APPS_FILE.exists() else {}
    for kind in (["real", "virtual"] if a.device_type == "both" else [a.device_type]):
        res = lt_api.upload_app(a.apk, kind, a.name)
        url = res.get("app_url") or res.get("app_id") or ""
        if not url:
            print("{}: upload gave no app_url: {}".format(kind, res))
            return 1
        saved[kind] = url
        print("{}: {}".format(kind, url))
    APPS_FILE.write_text(json.dumps(saved, indent=2))
    print("saved to {}".format(APPS_FILE.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
