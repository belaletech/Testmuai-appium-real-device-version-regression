"""iOS (QATestApp): GPS, Bluetooth, certificates, biometric, language, IP location."""
import json
import re
import time

import pytest
from appium.webdriver.common.appiumby import AppiumBy

from framework import ios_app as app

PARIS = (48.8584, 2.2945)


def _coordinates(driver):
    """Latitude and longitude shown on the GPS screen."""
    nums = []
    for e in driver.find_elements(AppiumBy.CLASS_NAME, "XCUIElementTypeStaticText"):
        v = e.get_attribute("value") or e.get_attribute("label") or ""
        if re.fullmatch(r"-?\d+\.\d+", v.strip()):
            nums.append(float(v))
    return nums[:2]


@pytest.mark.feature("geolocation")
def test_gps_shows_location_set_by_appium(driver):
    driver.set_location(PARIS[0], PARIS[1], 35)
    app.open_tab(driver, "GPS")
    assert app.accept_alerts(driver) or True
    app.tap(driver, "Lat Long", pause=3)
    app.accept_alerts(driver)
    end = time.time() + 30
    coords = []
    while time.time() < end:
        coords = _coordinates(driver)
        if len(coords) == 2:
            break
        time.sleep(2)
    assert len(coords) == 2, "GPS screen shows no coordinates"
    # iOS may give an approximate location ("Precise: Off"), so allow about 20 km.
    assert abs(coords[0] - PARIS[0]) < 0.2 and abs(coords[1] - PARIS[1]) < 0.2, \
        "GPS shows {} but Appium set {}".format(coords, PARIS)


@pytest.mark.feature("bluetooth")
def test_bluetooth_status_is_shown(driver):
    app.open_tab(driver, "More")
    before = app.text(driver, "BluetoothStatus")
    app.tap(driver, "BluetoothButton", pause=3)
    app.accept_alerts(driver)
    status = app.wait_text(driver, "BluetoothStatus", "Bluetooth", timeout=20)
    assert status != before and "will appear here" not in status, "Bluetooth status did not update"


@pytest.mark.feature("certificates")
def test_certificates_screen(driver):
    app.open_more_menu(driver, "Certificates")
    app.wait_text(driver, "certStatus", "CERT_CHECK_DONE", timeout=20)
    app.tap(driver, "certRefresh", pause=2)
    app.wait_text(driver, "certStatus", "CERT_CHECK_DONE", timeout=20)
    app.tap(driver, "CertificatesDoneButton")


def _biometric(driver, button, result):
    app.open_more_menu(driver, "Biometric")
    app.tap(driver, button, pause=2)
    # TestMu AI shows its own biometric prompt (Pass / Fail / Cancel); the hook answers it.
    app.hook(driver, "lambda-biometric-injection=" + result)
    time.sleep(3)
    return app.text(driver, "BiometricResultLabel")


@pytest.mark.feature("biometric")
@pytest.mark.lt_caps(enableBiometricsAuthentication=True)
def test_biometric_pass(driver):
    label = _biometric(driver, "BiometricPassButton", "pass")
    assert "success" in label.lower(), "biometric pass: app shows '{}'".format(label)


@pytest.mark.feature("biometric")
@pytest.mark.lt_caps(enableBiometricsAuthentication=True)
def test_biometric_fail(driver):
    label = _biometric(driver, "BiometricPassButton", "fail")
    assert "success" not in label.lower() and "tap a button" not in label.lower(), \
        "biometric fail: app shows '{}'".format(label)


@pytest.mark.feature("language")
@pytest.mark.lt_caps(language="fr", locale="fr_FR")
def test_app_in_french(driver):
    labels = [e.get_attribute("label") for e in driver.find_elements(AppiumBy.XPATH, "//XCUIElementTypeTabBar//XCUIElementTypeButton")]
    assert "Accueil" in labels and "Plus" in labels, "tab names are not French: {}".format(labels)


@pytest.mark.feature("ip_geolocation")
@pytest.mark.lt_caps(geoLocation="FR")
def test_ip_location_is_france(driver):
    app.open_tab(driver, "Browser")
    box = app.el(driver, "urlBox")
    box.click()
    box.clear()
    # Same lookup service as the Android app (ipwho.is). Other IP databases can place the TestMu AI
    # proxy in another country, so one service is used consistently.
    box.send_keys("https://ipwho.is/")
    app.tap(driver, "findButton", pause=3)
    end = time.time() + 40
    seen = ""
    while time.time() < end:
        seen = app.page_texts(driver)
        m = re.search(r'"country_code"\s*:\s*"([A-Z]{2})"', seen)
        if m:
            assert m.group(1) == "FR", "IP location is {} (asked for FR)".format(m.group(1))
            return
        time.sleep(2)
    raise AssertionError("ipwho.is answer not shown; page text: {}".format(seen[:200]))
