"""Reads config/matrix.yaml and the run settings that run_matrix.py passes as env vars."""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MATRIX = yaml.safe_load((ROOT / "config" / "matrix.yaml").read_text(encoding="utf-8"))

# YAML reads 1.21.0 as a string but 2.0 style keys could be floats; force strings.
MATRIX["appium_versions"] = {k: [str(v) for v in vs] for k, vs in MATRIX["appium_versions"].items()}
MATRIX["uiautomator2_driver_from_doc"] = {str(k): str(v) for k, v in MATRIX["uiautomator2_driver_from_doc"].items()}

APP_PACKAGE = "com.belaletech.testmufeaturelab"

# android (default) or ios. run_matrix.py --platform sets AFL_PLATFORM.
PLATFORM = os.environ.get("AFL_PLATFORM", "android")
IOS = MATRIX.get("ios", {})
IOS["appium_versions"] = {k: [str(v) for v in vs] for k, vs in IOS.get("appium_versions", {}).items()}
IOS["driver_from_doc"] = {str(k): str(v) for k, v in IOS.get("driver_from_doc", {}).items()}
IOS_BUNDLE = IOS.get("bundle_id", "QATestApp")


def platform_matrix(platform=None):
    """appium_versions, driver_from_doc, devices and features for one platform."""
    if (platform or PLATFORM) == "ios":
        return IOS
    return {"appium_versions": MATRIX["appium_versions"], "driver_from_doc": MATRIX["uiautomator2_driver_from_doc"],
            "devices": MATRIX["devices"], "features": MATRIX["features"]}


def feature_info(feature):
    return platform_matrix()["features"].get(feature, {"virtual": "yes"})


def virtual_support(feature):
    """Returns 'yes', 'no' or 'unclear'. YAML turns yes/no into True/False."""
    value = feature_info(feature).get("virtual", "yes")
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return str(value)


def credentials():
    user = os.environ.get("LT_USERNAME", "")
    key = os.environ.get("LT_ACCESS_KEY", "")
    if not user or not key:
        raise RuntimeError("LT_USERNAME and LT_ACCESS_KEY must be set (see README).")
    return user, key


class Run:
    """Settings for one pytest run (one device type + one Appium version)."""
    device_type = os.environ.get("AFL_DEVICE_TYPE", "local")          # real | virtual | local
    appium_version = os.environ.get("AFL_APPIUM_VERSION", "local")
    app = os.environ.get("AFL_APP", "")                                # lt://APP... or local .apk path
    device_name = os.environ.get("AFL_DEVICE_NAME", "")
    platform_version = os.environ.get("AFL_PLATFORM_VERSION", "")
    build = os.environ.get("AFL_BUILD", "TestMuFeatureLab regression")
    results_dir = os.environ.get("AFL_RESULTS_DIR", str(ROOT / "results" / "adhoc"))
    local_hub = os.environ.get("AFL_LOCAL_HUB", "http://127.0.0.1:4723")
    media_url = os.environ.get("LT_MEDIA_URL", "")                    # lt://MEDIA... for image injection
    if not media_url and (ROOT / ".lt_apps.json").exists():
        import json as _json
        media_url = _json.loads((ROOT / ".lt_apps.json").read_text()).get("media", "")

    @staticmethod
    def media(key):
        """lt://MEDIA... id for media, media_video, media_audio, media_doc_pdf, media_doc_txt.
        run_matrix.py uploads the media at the start of each run (AFL_MEDIA_FILE); else .lt_apps.json is used."""
        run_file = os.environ.get("AFL_MEDIA_FILE", "")
        path = Path(run_file) if run_file and Path(run_file).exists() else ROOT / ".lt_apps.json"
        if not path.exists():
            return ""
        import json as _json
        data = _json.loads(path.read_text())
        if PLATFORM == "ios" and not run_file:
            return data.get("ios_" + key, "")
        return data.get(key, "")
