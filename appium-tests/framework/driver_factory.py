"""Builds capabilities and starts an Appium session (TestMu AI cloud or local)."""
import time
from urllib.parse import quote

from appium import webdriver
from appium.options.common import AppiumOptions
from appium.webdriver.client_config import AppiumClientConfig

from framework.settings import MATRIX, PLATFORM, Run, credentials


def build_caps(test_name, extra_lt_caps=None):
    if PLATFORM == "ios":
        lt = {
            "w3c": True,
            "platformName": "iOS",
            "deviceName": Run.device_name,
            "platformVersion": Run.platform_version,
            "app": Run.app,
            "isRealMobile": Run.device_type == "real",
            "appiumVersion": Run.appium_version,
            "build": Run.build,
            "name": test_name,
            "project": "QATestApp iOS",
            # Pop-ups are handled by the tests (TestMu AI refuses autoAcceptAlerts with biometric).
            "autoAcceptAlerts": False,
            "autoDismissAlerts": False,
            "devicelog": True,
            "video": True,
        }
        lt.update(extra_lt_caps or {})
        return {"platformName": "iOS", "lt:options": lt}
    if Run.device_type == "local":
        caps = {
            "platformName": "Android",
            "appium:automationName": "UiAutomator2",
            "appium:app": Run.app,
            "appium:autoGrantPermissions": True,
            "appium:newCommandTimeout": 120,
            "appium:chromedriverAutodownload": True,
        }
        if Run.device_name:
            caps["appium:deviceName"] = Run.device_name
        return caps

    lt = {
        "w3c": True,
        "platformName": "Android",
        "deviceName": Run.device_name,
        "platformVersion": Run.platform_version,
        "app": Run.app,
        # doc: isRealMobile false = emulator, true = real device
        "isRealMobile": Run.device_type == "real",
        "appiumVersion": Run.appium_version,
        "build": Run.build,
        "name": test_name,
        "project": "TestMuFeatureLab",
        "autoGrantPermissions": True,
        "devicelog": True,
        "video": True,
    }
    lt.update(extra_lt_caps or {})
    return {"platformName": "Android", "lt:options": lt}


def hub_url():
    if Run.device_type == "local":
        return Run.local_hub
    user, key = credentials()
    host = MATRIX["hub_url"].replace("https://", "")
    return "https://{}:{}@{}".format(quote(user, safe=""), quote(key, safe=""), host)


# Words in a TestMu AI error that mean "busy, try again later" (queue or parallel limit full).
BUSY_WORDS = ("queue", "concurren", "parallel", "limit reached", "too many", "capacity",
              # network drops on our side: try again too
              "failed to resolve", "name resolution", "connection reset", "connection aborted",
              "max retries exceeded", "temporarily unavailable",
              # first session with injection/profiling caps after an app upload: TestMu AI updates the app
              "few seconds to update the app")
QUEUE_RETRY_MINUTES = 20


def start_driver(test_name, extra_lt_caps=None):
    """Start a session. While the cloud queue is full, wait and retry instead of failing."""
    options = AppiumOptions()
    options.load_capabilities(build_caps(test_name, extra_lt_caps))
    url = hub_url()
    deadline = time.time() + QUEUE_RETRY_MINUTES * 60
    wait_s = 20
    while True:
        try:
            # long HTTP timeout: a queued session request can take minutes to start
            config = AppiumClientConfig(remote_server_addr=url, timeout=900)
            driver = webdriver.Remote(url, options=options, client_config=config)
            driver.implicitly_wait(0)
            return driver
        except Exception as e:
            busy = any(w in str(e).lower() for w in BUSY_WORDS)
            if Run.device_type == "local" or not busy or time.time() > deadline:
                raise
            time.sleep(wait_s)
            wait_s = min(wait_s * 2, 120)
