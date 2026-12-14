"""iOS (QATestApp): launch, tabs, typing, buttons, browser, app lifecycle, screenshots, device info."""
import base64
import time

import pytest
from appium.webdriver.common.appiumby import AppiumBy

from framework import ios_app as app
from framework.settings import IOS_BUNDLE, Run


@pytest.mark.feature("launch")
def test_app_launch_shows_tab_bar(driver):
    for tab in app.TABS:
        assert app.el(driver, tab).is_displayed(), "tab '{}' not shown".format(tab)


@pytest.mark.feature("navigation")
def test_every_tab_opens_its_screen(driver):
    checks = {"Browser": "urlBox", "Home": "AvCamera", "GPS": "Lat Long", "More": "BluetoothButton"}
    for tab, element in checks.items():
        app.open_tab(driver, tab)
        assert app.el(driver, element), "{} tab: '{}' missing".format(tab, element)


@pytest.mark.feature("text_input")
def test_type_text(driver):
    # Note: this app's text boxes have no Done key and Return does not close the keyboard, so Appium's
    # hide_keyboard cannot close it ("Did not know how to dismiss the keyboard"). Only typing is tested.
    app.open_tab(driver, "Home")
    box = app.el(driver, "enterText")
    box.click()
    box.clear()
    box.send_keys("Hello TestMu iOS")
    assert "Hello TestMu iOS" in app.text(driver, "enterText")
    assert driver.find_elements(AppiumBy.CLASS_NAME, "XCUIElementTypeKeyboard"), "keyboard did not open"


@pytest.mark.feature("buttons")
def test_tap_button_shows_message(driver):
    app.open_tab(driver, "Home")
    app.tap(driver, "tapButton")
    app.wait_text(driver, "buttonText", "Tap Button Clicked", timeout=10)


@pytest.mark.feature("buttons")
def test_click_button_shows_message(driver):
    app.open_tab(driver, "Home")
    app.tap(driver, "clickButton")
    app.wait_text(driver, "buttonText", "Click Button Clicked", timeout=10)


@pytest.mark.feature("browser")
def test_browser_opens_a_web_page(driver):
    app.open_tab(driver, "Browser")
    box = app.el(driver, "urlBox")
    box.click()
    box.clear()
    box.send_keys("https://example.com")
    app.tap(driver, "findButton", pause=3)
    end = time.time() + 30
    while "Example Domain" not in app.page_texts(driver):
        assert time.time() < end, "example.com did not load in the in-app browser"
        time.sleep(2)


@pytest.mark.feature("live_webview")
def test_live_tab_loads_web_content(driver):
    app.open_tab(driver, "Live")
    end = time.time() + 40
    while not driver.find_elements(AppiumBy.CLASS_NAME, "XCUIElementTypeLink"):
        assert time.time() < end, "Live tab web page did not load"
        time.sleep(2)


@pytest.mark.feature("app_lifecycle")
def test_background_terminate_activate(driver):
    app.open_tab(driver, "More")
    driver.background_app(3)
    assert app.el(driver, "BluetoothButton"), "app did not come back after background"
    driver.terminate_app(IOS_BUNDLE)
    assert driver.query_app_state(IOS_BUNDLE) in (1, 0), "app still running after terminate"
    driver.activate_app(IOS_BUNDLE)
    assert driver.query_app_state(IOS_BUNDLE) == 4, "app not in foreground after activate"
    assert app.el(driver, "Home")


@pytest.mark.feature("screenshot")
def test_screenshot_and_page_source(driver):
    png = base64.b64decode(driver.get_screenshot_as_base64())
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 10000, "screenshot is not a real PNG"
    assert "XCUIElementTypeTabBar" in driver.page_source


@pytest.mark.feature("orientation")
def test_rotate_device(driver):
    driver.orientation = "LANDSCAPE"
    time.sleep(2)
    assert driver.orientation == "LANDSCAPE"
    driver.orientation = "PORTRAIT"
    time.sleep(2)
    assert driver.orientation == "PORTRAIT"
    assert app.el(driver, "Home")


@pytest.mark.feature("device_info")
def test_device_info_matches_caps(driver):
    caps = driver.capabilities
    assert str(caps.get("platformName", "")).lower() == "ios"
    version = str(caps.get("platformVersion") or "")
    if Run.device_type != "local":
        import re
        assert re.match(Run.platform_version, version), "iOS {} does not match {}".format(version, Run.platform_version)
    size = driver.get_window_size()
    assert size["width"] > 300 and size["height"] > 600
