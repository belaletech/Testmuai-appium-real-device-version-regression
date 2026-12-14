"""pytest wiring: one Appium session per test, support checks, and a JSON result per test."""
import json
import os
import re
import time
from pathlib import Path

import pytest

from framework.driver_factory import start_driver
from framework.settings import Run, feature_info, virtual_support


def _feature(item):
    m = item.get_closest_marker("feature")
    return m.args[0] if m else "general"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)


@pytest.fixture
def driver(request):
    item = request.node
    feature = _feature(item)
    info = feature_info(feature)

    # Skip before opening a session, so no cloud minutes are wasted.
    if Run.device_type == "virtual" and virtual_support(feature) == "no":
        pytest.skip("NOT SUPPORTED (virtual): " + info.get("source", "TestMu AI docs"))
    if Run.device_type == "local" and info.get("testmu_only"):
        pytest.skip("TestMu AI cloud feature: not run locally")

    marker = item.get_closest_marker("lt_caps")
    extra = dict(marker.kwargs) if marker else {}
    # A value can be a function, so caps like media ids are read when the test starts.
    extra = {k: (v() if callable(v) else v) for k, v in extra.items()}
    name = "{} [{} {}]".format(item.name, Run.device_type, Run.appium_version)

    drv = start_driver(name, extra)
    item.session_id = drv.session_id
    caps = drv.capabilities or {}
    item.actual_device = " ".join(str(x) for x in (
        caps.get("deviceModel") or caps.get("deviceName") or caps.get("appium:deviceName") or "",
        caps.get("platformVersion") or caps.get("appium:platformVersion") or "") if x).strip()
    yield drv

    failed = any(getattr(item, "rep_" + p, None) is not None and getattr(item, "rep_" + p).failed
                 for p in ("setup", "call"))
    if Run.device_type != "local":
        try:
            drv.execute_script("lambda-status=" + ("failed" if failed else "passed"))
        except Exception:
            pass
    try:
        drv.quit()
    except Exception:
        pass


def _status(item, rep_setup, rep_call):
    """Turn pytest outcome into the report label."""
    feature = _feature(item)
    if Run.device_type == "virtual":
        support = virtual_support(feature)
    else:  # a feature can say "real: unclear" when the docs do not promise it on real devices either
        support = str(feature_info(feature).get("real", "yes")).lower()
    rep = rep_call or rep_setup
    if rep.skipped:
        reason = rep.longrepr[2] if isinstance(rep.longrepr, tuple) else str(rep.longrepr)
        reason = re.sub(r"^Skipped: ", "", reason)
        if reason.startswith("NOT SUPPORTED (virtual)"):
            return "NOT SUPPORTED (virtual)", reason
        return "SKIPPED", reason
    if rep_setup is not None and rep_setup.failed:
        return "ERROR", _short(rep_setup)
    if rep_call is not None and rep_call.failed:
        return ("FAIL (docs unclear)" if support == "unclear" else "FAIL"), _short(rep_call)
    return "PASS", ""


def _short(rep):
    text = str(rep.longrepr)
    lines = [l for l in text.splitlines() if l.startswith("E ")]
    msg = " ".join(l[1:].strip() for l in lines[:3]) or text.splitlines()[-1]
    return msg[:400]




@pytest.hookimpl(trylast=True)
def pytest_runtest_teardown(item, nextitem):
    rep_setup = getattr(item, "rep_setup", None)
    rep_call = getattr(item, "rep_call", None)
    if rep_setup is None:
        return
    status, message = _status(item, rep_setup, rep_call)
    out = Path(Run.results_dir) / "tests"
    out.mkdir(parents=True, exist_ok=True)
    record = {
        "device_type": Run.device_type,
        "appium_version": Run.appium_version,
        "device": "{} {}".format(Run.device_name, Run.platform_version).strip(),
        "test": item.name,
        "feature": _feature(item),
        "status": status,
        "message": message,
        "session_id": getattr(item, "session_id", None),
        "actual_device": getattr(item, "actual_device", None),
        "duration_s": round((rep_call.duration if rep_call else 0) + rep_setup.duration, 1),
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    fname = "{}_{}_{}.json".format(Run.device_type, Run.appium_version, item.name)
    (out / fname).write_text(json.dumps(record, indent=2), encoding="utf-8")
