"""TestMu AI REST API helpers (doc: https://www.testmuai.com/support/docs/OpenAPI.md, App Automation)."""
import re
import time

import requests

from framework.settings import MATRIX, credentials

APPIUM_RE = [r"Welcome to Appium v(\d+\.\d+\.\d+)", r"Appium v(\d+\.\d+\.\d+)"]
DRIVER_RE = [
    r"AndroidUiautomator2Driver \(v(\d+\.\d+\.\d+)\)",
    r"appium-uiautomator2-driver@(\d+\.\d+\.\d+)",
    r"uiautomator2@(\d+\.\d+\.\d+)",
    r"[Uu]i[Aa]utomator2 [Dd]river v?(\d+\.\d+\.\d+)",
]


def _first(patterns, text):
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(1)
    return None


def appium_log(session_id, timeout=60, tries=8, wait_s=20):
    """GET /sessions/{id}/log/appium -> plain text log.
    The log is ready a little after the session ends, so retry for a few minutes."""
    url = "{}/sessions/{}/log/appium".format(MATRIX["api_base"], session_id)
    for i in range(tries):
        r = requests.get(url, auth=credentials(), timeout=timeout)
        if r.status_code == 200 and "Appium" in r.text:
            return r.text
        if i < tries - 1:
            time.sleep(wait_s)
    r.raise_for_status()
    return r.text


XCUITEST_RE = [
    r"XCUITestDriver \(v(\d+\.\d+\.\d+)\)",
    r"appium-xcuitest-driver@(\d+\.\d+\.\d+)",
    r"xcuitest@(\d+\.\d+\.\d+)",
    r"[Xx][Cc][Uu][Ii][Tt]est [Dd]river v?(\d+\.\d+\.\d+)",
    r"appium-xcuitest-driver/(\d+\.\d+\.\d+)",
    r"appium-xcuitest-driver[^\n]{0,40}?v(\d+\.\d+\.\d+)",
]


def versions_from_log(text, platform="android"):
    """Read the Appium server version and the driver version (UiAutomator2 or XCUITest) from an Appium log.
    The key stays "uiautomator2" so the report code works for both platforms."""
    return {"appium": _first(APPIUM_RE, text),
            "uiautomator2": _first(XCUITEST_RE if platform == "ios" else DRIVER_RE, text)}


def list_devices(region="us"):
    url = "{}/list".format(MATRIX["api_base"])
    r = requests.get(url, params={"region": region}, auth=credentials(), timeout=60)
    r.raise_for_status()
    return r.json()


def upload_app(path, device_type, name):
    """POST the APK to the real or virtual upload endpoint. Returns the JSON response."""
    url = MATRIX["upload_url"][device_type]
    with open(path, "rb") as f:
        r = requests.post(url, auth=credentials(), files={"appFile": f},
                          data={"name": name}, timeout=600)
    r.raise_for_status()
    return r.json()


MEDIA_UPLOAD_HOSTS = (
    "https://api.lambdatest.com",        # upload-media, video-injection and audio-injection docs
    "https://mobile-mgm.lambdatest.com",  # camera-image-injection doc
)


def upload_media(path, media_type="image", custom_id="afl_media"):
    """Upload a file to TestMu AI media storage. Returns the lt://MEDIA... URL.
    media_type: image (JPG/PNG, 10 MB), video (MP4, 50 MB), audio (MP3/WAV, 200 MB), doc (PDF/TXT/..., 15 MB).
    docs: https://www.testmuai.com/support/docs/upload-media/ , .../video-injection/ , .../audio-injection/ ,
          .../camera-image-injection/"""
    errors = []
    for host in MEDIA_UPLOAD_HOSTS:
        try:
            with open(path, "rb") as f:
                r = requests.post(host + "/mfs/v1.0/media/upload", auth=credentials(),
                                  files={"media_file": f}, data={"type": media_type, "custom_id": custom_id},
                                  timeout=300)
            r.raise_for_status()
            url = r.json().get("media_url", "")
            if url:
                return url
            errors.append("{}: no media_url in {}".format(host, r.text[:200]))
        except Exception as e:
            errors.append("{}: {}".format(host, e))
    raise RuntimeError("media upload failed: " + " | ".join(errors))
