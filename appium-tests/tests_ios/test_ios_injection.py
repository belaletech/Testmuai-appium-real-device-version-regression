"""iOS (QATestApp): TestMu AI camera image injection, QR injection and audio injection, checked on screen.

Flow (TestMu AI docs): upload the media with the media API -> lt://MEDIA id (run_matrix.py does this at the start
of a run) -> start the session with the feature's capability -> trigger the hook with the id -> open the camera or
mic in the app -> check what the app shows.
  https://www.testmuai.com/support/docs/camera-image-injection/
  https://www.testmuai.com/support/docs/audio-injection/

AvCamera and the QR scanner capture the moment they open, so the image hook is sent just before tapping them.
"""
import time

import pytest

from framework import ios_app as app
from framework.settings import Run


def _media(key):
    url = Run.media(key)
    if not url:
        pytest.skip("No uploaded media id for {} - run_matrix.py uploads it at the start of a run".format(key))
    return url


@pytest.mark.feature("image_injection")
@pytest.mark.lt_caps(enableImageInjection=True, media=lambda: Run.media("media"))
def test_image_injection_avcamera_red_photo(driver):
    media = _media("media")
    app.open_tab(driver, "Home")
    app.hook(driver, "lambda-image-injection=" + media)
    app.tap(driver, "AvCamera", pause=2)
    app.wait_text(driver, "enterText", "Photo captured successfully", timeout=30)
    colour = app.main_colour(app.el(driver, "capturedImageView").screenshot_as_png)
    assert colour == "Red", "captured photo is {}, expected the injected red picture".format(colour)


@pytest.mark.feature("image_injection")
@pytest.mark.lt_caps(enableImageInjection=True, media=lambda: Run.media("media"))
def test_image_injection_system_camera_red_photo(driver):
    media = _media("media")
    app.open_tab(driver, "Home")
    app.hook(driver, "lambda-image-injection=" + media)
    app.tap(driver, "Camera", pause=3)
    app.accept_alerts(driver)
    app.tap(driver, "PhotoCapture", timeout=20, pause=3)       # system camera: take the picture
    app.tap(driver, "Use Photo", timeout=30, pause=2)
    app.wait_text(driver, "enterText", "Image captured successfully", timeout=30)
    colour = app.main_colour(app.el(driver, "capturedImageView").screenshot_as_png)
    assert colour == "Red", "captured photo is {}, expected the injected red picture".format(colour)


@pytest.mark.feature("qr_injection")
@pytest.mark.lt_caps(enableImageInjection=True, media=lambda: Run.media("media_qr"))
def test_qr_injection_is_decoded(driver):
    media = _media("media_qr")
    app.open_tab(driver, "Home")
    app.hook(driver, "lambda-image-injection=" + media)
    app.tap(driver, "QRButton", pause=2)
    app.wait_text(driver, "enterText", "TESTMU-QR-12345", timeout=40)


@pytest.mark.feature("audio_injection")
@pytest.mark.lt_caps(enableAudioInjection=True, media=lambda: Run.media("media_speech"))
def test_audio_injection_speech_transcript(driver):
    media = _media("media_speech")
    app.open_tab(driver, "More")
    app.tap(driver, "AudioInjectionButton", pause=2)
    end = time.time() + 90                                     # mic + speech permission pop-ups, then listening
    while "Listening started" not in (app.text(driver, "audioLogView") or ""):
        assert time.time() < end, "the app never started listening"
        app.accept_alerts(driver)
        time.sleep(2)
    app.hook(driver, "lambda-audio-injection=" + media)
    app.hook(driver, "lambda-audio-start")
    try:
        app.wait_text(driver, "transcriptText", "audio injection", timeout=45)
    finally:
        try:
            app.hook(driver, "lambda-audio-stop")
        except Exception:
            pass
