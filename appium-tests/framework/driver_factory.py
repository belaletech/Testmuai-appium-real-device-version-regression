"""Builds capabilities and starts an Appium session (TestMu AI cloud or local)."""
from urllib.parse import quote

from appium import webdriver
from appium.options.common import AppiumOptions

from framework.settings import MATRIX, Run, credentials


def build_caps(test_name, extra_lt_caps=None):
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
        "project": "AppiumFeatureLab",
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


def start_driver(test_name, extra_lt_caps=None):
    options = AppiumOptions()
    options.load_capabilities(build_caps(test_name, extra_lt_caps))
    driver = webdriver.Remote(hub_url(), options=options)
    driver.implicitly_wait(0)
    return driver
