"""WebView, location, clipboard, notification, rotation, app lifecycle, files, deep link, device info."""
import base64
import re
import time

import pytest
from appium.webdriver.common.appiumby import AppiumBy

from framework import app
from framework.settings import APP_PACKAGE, Run


@pytest.mark.feature("webview")
def test_webview_context_switch(driver):
    app.open_tile(driver, "webview")
    app.el(driver, "screen_title")  # the WebView itself has no resource-id on some emulators
    webview = None
    end = time.time() + 30
    while time.time() < end and not webview:
        webview = next((c for c in driver.contexts if c.startswith("WEBVIEW")), None)
        time.sleep(1)
    assert webview, "no WEBVIEW context, contexts={}".format(driver.contexts)
    driver.switch_to.context(webview)
    try:
        driver.find_element(AppiumBy.CSS_SELECTOR, "#web_name").send_keys("Belal")
        driver.find_element(AppiumBy.CSS_SELECTOR, "#web_submit").click()
        out = driver.find_element(AppiumBy.CSS_SELECTOR, "#web_output").text
        assert out == "Hello, Belal!"
    finally:
        driver.switch_to.context("NATIVE_APP")
    assert driver.current_context == "NATIVE_APP"
    app.el(driver, "screen_title")  # native element is found again


@pytest.mark.feature("geolocation")
def test_set_geolocation(driver):
    lat, lng = 28.6139, 77.2090  # New Delhi
    try:
        driver.set_location(lat, lng, 0)
    except Exception:
        driver.execute_script("mobile: setGeolocation", {"latitude": lat, "longitude": lng})
    app.open_tile(driver, "geolocation")
    app.el(driver, "btn_get_location").click()
    app.wait_text(driver, "location_result", "28.61", timeout=30)


@pytest.mark.feature("clipboard")
def test_clipboard_set_and_get(driver):
    app.open_tile(driver, "clipboard")
    driver.set_clipboard_text("AFL-from-appium")
    app.el(driver, "btn_paste").click()
    app.wait_text(driver, "clipboard_result", "Clipboard: AFL-from-appium")
    app.el(driver, "input_clipboard").send_keys("AFL-from-app")
    app.el(driver, "btn_copy").click()
    assert driver.get_clipboard_text() == "AFL-from-app"


@pytest.mark.feature("notification")
def test_notification_shade(driver):
    app.open_tile(driver, "notification")
    app.el(driver, "btn_send_notification").click()
    app.wait_text(driver, "notification_result", "Notification sent")
    driver.open_notifications()
    try:
        app.wait(driver, 15).until(lambda d: d.find_element(
            AppiumBy.XPATH, '//*[@text="Hello from AppiumFeatureLab notification"]'))
    finally:
        driver.back()


@pytest.mark.feature("orientation")
def test_rotate_device(driver):
    app.open_tile(driver, "device_info")
    try:
        driver.orientation = "LANDSCAPE"
        app.wait_text(driver, "info_orientation", "Landscape")
    finally:
        driver.orientation = "PORTRAIT"
    app.wait_text(driver, "info_orientation", "Portrait")


@pytest.mark.feature("app_lifecycle")
def test_background_terminate_activate(driver):
    app.wait_home(driver)
    driver.background_app(3)
    app.wait_home(driver)
    assert driver.query_app_state(APP_PACKAGE) == 4  # running in foreground
    driver.terminate_app(APP_PACKAGE)
    assert driver.query_app_state(APP_PACKAGE) in (1, 2)  # not running / in background
    driver.activate_app(APP_PACKAGE)
    app.wait_home(driver)


@pytest.mark.feature("file_transfer")
def test_push_and_pull_file(driver):
    path = "/sdcard/Download/afl_push_test.txt"
    data = "AppiumFeatureLab push/pull {}".format(int(time.time())).encode()
    driver.push_file(path, base64.b64encode(data).decode())
    assert base64.b64decode(driver.pull_file(path)) == data


@pytest.mark.feature("deep_link")
def test_deep_link_opens_about(driver):
    app.wait_home(driver)
    driver.execute_script("mobile: deepLink", {"url": "appiumfeaturelab://about", "package": APP_PACKAGE})
    assert app.text_of(driver, "about_app_name") == "AppiumFeatureLab"


@pytest.mark.feature("device_info")
def test_device_info_matches_caps(driver):
    app.open_tile(driver, "device_info")
    android = app.text_of(driver, "info_android_version")
    assert android.startswith("Android: ")
    if Run.platform_version:
        # platformVersion may be a regex like "1[34]"
        actual = android.replace("Android: ", "")
        assert re.match(r"(?:{})(?:\.|$)".format(Run.platform_version), actual), \
            "{} does not match platformVersion {}".format(actual, Run.platform_version)


@pytest.mark.feature("screenshot")
def test_screenshot_and_page_source(driver):
    app.wait_home(driver)
    png = driver.get_screenshot_as_png()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 5000
    assert "feature_list" in driver.page_source
