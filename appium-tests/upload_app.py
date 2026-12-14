"""
Upload the TestMuFeatureLab APK to TestMu AI and save the app URLs to .lt_apps.json.

  python upload_app.py --device-type both
  python upload_app.py --device-type real --apk path\\to\\app-debug.apk
  python upload_app.py --media-kit          # upload the test media in media/ (image, video, audio, docs)
"""
import argparse
import json
import sys

from pathlib import Path

from framework import lt_api
from run_matrix import APPS_FILE, DEFAULT_APK

MEDIA_DIR = Path(__file__).parent / "media"
# key in .lt_apps.json -> (file in media/, TestMu AI media type)
MEDIA_KIT = {
    "media": ("testmu_red.png", "image"),            # image injection (and uploadMedia)
    "media_video": ("testmu_green.mp4", "video"),    # video injection (and uploadMedia)
    "media_audio": ("testmu_tone_1khz.wav", "audio"),  # audio injection
    "media_doc_pdf": ("testmu_sample.pdf", "doc"),   # uploadMedia: files go to Download
    "media_doc_txt": ("testmu_sample.txt", "doc"),
}


def main():
    p = argparse.ArgumentParser()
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
