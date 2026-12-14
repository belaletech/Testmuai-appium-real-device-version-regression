"""
Upload the TestMuFeatureLab APK to TestMu AI and save the app URLs to .lt_apps.json.

  python upload_app.py --device-type both
  python upload_app.py --device-type real --apk path\\to\\app-debug.apk
  python upload_app.py --media-kit          # upload the test media in media/ (image, video, audio, docs)
  python upload_app.py --platform ios --device-type real --ipa path\\to\\QATestApp.ipa
"""
import argparse
import json
import sys

from pathlib import Path

from framework import lt_api
from framework.media import MEDIA_DIR, MEDIA_KIT
from run_matrix import APPS_FILE, DEFAULT_APK



def main():
    p = argparse.ArgumentParser()
    p.add_argument("--platform", choices=["android", "ios"], default="android")
    p.add_argument("--ipa", help="iOS app (.ipa) for --platform ios")
    p.add_argument("--device-type", choices=["real", "virtual", "both"], default="both")
    p.add_argument("--apk", default=str(DEFAULT_APK))
    p.add_argument("--name", default="TestMuFeatureLab")
    p.add_argument("--media", help="also upload this JPG/PNG for camera image injection")
    p.add_argument("--media-kit", action="store_true",
                   help="upload the files in media/ (image, video, audio, docs) and skip the APK upload")
    a = p.parse_args()

    saved = json.loads(APPS_FILE.read_text()) if APPS_FILE.exists() else {}
    if a.media_kit:
        for key, (name, kind) in MEDIA_KIT.items():
            try:
                url = lt_api.upload_media(MEDIA_DIR / name, kind, custom_id=Path(name).stem)
            except Exception as e:
                print("{}: {}".format(name, e))
                return 1
            saved[key] = url
            APPS_FILE.write_text(json.dumps(saved, indent=2))
            print("{:<22} {:<6} {}".format(name, kind, url))
        print("saved to {}".format(APPS_FILE.name))
        return 0
    if a.media:
        media = lt_api.upload_media(a.media, "image")
        if not media:
            print("media upload gave no media_url")
            return 1
        saved["media"] = media
        APPS_FILE.write_text(json.dumps(saved, indent=2))
        print("media: {}".format(media))
    if a.platform == "ios" and not a.ipa:
        print("--platform ios needs --ipa path\\to\\app.ipa")
        return 1
    for kind in (["real", "virtual"] if a.device_type == "both" else [a.device_type]):
        try:
            if a.platform == "ios":
                res = lt_api.upload_app(a.ipa, kind, "QATestApp-iOS")
            else:
                res = lt_api.upload_app(a.apk, kind, a.name)
        except Exception as e:
            print("{}: upload failed: {}".format(kind, e))
            return 1
        url = res.get("app_url") or res.get("app_id") or ""
        if not url:
            print("{}: upload gave no app_url: {}".format(kind, res))
            return 1
        key = kind if a.platform == "android" else "ios_" + kind
        saved[key] = url
        APPS_FILE.write_text(json.dumps(saved, indent=2))
        print("{}: {}".format(key, url))
    print("saved to {}".format(APPS_FILE.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
