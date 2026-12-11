"""TestMu AI cloud features: camera image injection, biometric injection, network throttling.
Capabilities and hooks are from the TestMu AI docs (links in config/matrix.yaml)."""
import time

import pytest

from framework import app
from framework.settings import Run


def _tap_until(driver, button, result, expected, timeout=60):
    """Tap the button again and again until the result box shows the expected text."""
    end = time.time() + timeout
    last = None
    while time.time() < end:
        app.el(driver, button).click()
        time.sleep(5)
        last = app.text_of(driver, result)
        if expected in last:
            return last
    raise AssertionError("{!r} never showed {!r}; last text was {!r}".format(result, expected, last))


@pytest.mark.feature("image_injection")
@pytest.mark.lt_caps(enableImageInjection=True)
def test_camera_image_injection(driver):
    if not Run.media_url:
        pytest.skip("Set LT_MEDIA_URL (lt://MEDIA...) to run image injection - see README")
    app.open_tile(driver, "camera")
    app.wait_text(driver, "camera_result", "Camera ready", timeout=30)
    driver.execute_script("lambda-image-injection=" + Run.media_url)
    app.el(driver, "btn_capture").click()
    app.wait_text(driver, "camera_result", "Photo captured", timeout=30)


@pytest.mark.feature("biometric")
@pytest.mark.lt_caps(enableBiometricsAuthentication=True)
def test_biometric_pass(driver):
    app.open_tile(driver, "biometric")
    app.el(driver, "btn_authenticate").click()
    time.sleep(3)  # the system fingerprint prompt now covers the app
    driver.execute_script("lambda-biometric-injection=pass")
    app.wait_text(driver, "biometric_result", "Authentication succeeded", timeout=30)


@pytest.mark.feature("network_throttling")
@pytest.mark.lt_caps(network=True, networkProfile="default")  # doc: updateNetworkProfile needs networkProfile at start
def test_network_offline_then_online(driver):
    app.open_tile(driver, "network")
    _tap_until(driver, "btn_check_network", "network_result", "Request: HTTP 204")  # online first
    driver.execute_script("updateNetworkProfile=offline")
    _tap_until(driver, "btn_check_network", "network_result", "Request: failed")
    driver.execute_script("updateNetworkProfile=default")
    _tap_until(driver, "btn_check_network", "network_result", "Request: HTTP 204")
