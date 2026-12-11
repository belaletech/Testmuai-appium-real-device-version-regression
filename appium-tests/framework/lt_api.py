"""TestMu AI REST API helpers (doc: https://www.testmuai.com/support/docs/OpenAPI.md, App Automation)."""
import re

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


def appium_log(session_id, timeout=60):
    """GET /sessions/{id}/log/appium -> plain text log."""
    url = "{}/sessions/{}/log/appium".format(MATRIX["api_base"], session_id)
    r = requests.get(url, auth=credentials(), timeout=timeout)
    r.raise_for_status()
    return r.text


def versions_from_log(text):
    """Read the Appium server version and UiAutomator2 driver version from an Appium log."""
    return {"appium": _first(APPIUM_RE, text), "uiautomator2": _first(DRIVER_RE, text)}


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
