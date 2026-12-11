"""TestMu AI cloud features: camera image injection, biometric injection, network throttling.
Capabilities and hooks are from the TestMu AI docs (links in config/matrix.yaml)."""
import pytest

from framework import app
from framework.settings import Run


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
    app.wait_text(driver, "biometric_result", "Waiting for biometric", timeout=15)
    driver.execute_script("lambda-biometric-injection=pass")
    app.wait_text(driver, "biometric_result", "Authentication succeeded", timeout=30)


@pytest.mark.feature("network_throttling")
@pytest.mark.lt_caps(network=True)
def test_network_offline_then_online(driver):
    app.open_tile(driver, "network")
    driver.execute_script("updateNetworkProfile=offline")
    app.el(driver, "btn_check_network").click()
    app.wait_text(driver, "network_result", "Request: failed", timeout=40)
    driver.execute_script("updateNetworkProfile=default")
    app.el(driver, "btn_check_network").click()
    app.wait_text(driver, "network_result", "Request: HTTP 204", timeout=40)
