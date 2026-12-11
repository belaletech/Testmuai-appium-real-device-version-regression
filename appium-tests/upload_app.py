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
    p.add_argument("--media", help="also upload this JPG/PNG for camera image injection")
    a = p.parse_args()

    saved = json.loads(APPS_FILE.read_text()) if APPS_FILE.exists() else {}
    if a.media:
        media = lt_api.upload_media(a.media)
        if not media:
            print("media upload gave no media_url")
            return 1
        saved["media"] = media
        APPS_FILE.write_text(json.dumps(saved, indent=2))
        print("media: {}".format(media))
    for kind in (["real", "virtual"] if a.device_type == "both" else [a.device_type]):
        try:
            res = lt_api.upload_app(a.apk, kind, a.name)
        except Exception as e:
            print("{}: upload failed: {}".format(kind, e))
            return 1
        url = res.get("app_url") or res.get("app_id") or ""
        if not url:
            print("{}: upload gave no app_url: {}".format(kind, res))
            return 1
        saved[kind] = url
        APPS_FILE.write_text(json.dumps(saved, indent=2))
        print("{}: {}".format(kind, url))
    print("saved to {}".format(APPS_FILE.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
