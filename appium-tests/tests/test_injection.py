"""TestMu AI media features, done the way the docs say, and checked on the app's UI:

1. Upload the media with the media API -> lt://MEDIA id  (python upload_app.py --media-kit)
2. Turn the feature on with its capability, inject with the lambda-* hook BEFORE the app opens the camera/mic.
3. The app shows what it really received: the photo's main colour (red image), the video's colour
   (green video), the pitch the mic hears (1000 Hz tone), and the uploaded file names.

Docs:
  https://www.testmuai.com/support/docs/upload-media/
  https://www.testmuai.com/support/docs/camera-image-injection/
  https://www.testmuai.com/support/docs/video-injection/
  https://www.testmuai.com/support/docs/audio-injection/
"""
import re
import time

import pytest

from framework import app
from framework.settings import Run

# Real devices listed as supported on the audio injection doc (Android).
# The audio check on TestMu AI wants a plain version number (a regex here is refused), so we use 14:
# Galaxy S23 (14), Galaxy S24 (14) and Pixel 8 (14) are on the doc's list.
AUDIO_DEVICES = "Galaxy S23|Galaxy S24|Pixel 8"
AUDIO_ANDROID = "14"


def _need(key):
    url = Run.media(key)
    if not url:
        pytest.skip("No {} in .lt_apps.json - run: python upload_app.py --media-kit".format(key))
    return url


def _hook(driver, script):
    """Run a lambda-* hook. A 403 means the feature is not enabled for this account/plan."""
    try:
        return driver.execute_script(script)
    except Exception as e:
        if "403" in str(e) or "orbidden" in str(e):
            pytest.skip("{} refused (403): feature not enabled for this account/plan".format(script.split("=")[0]))
        raise


def _tap_until_text(driver, button, field, expected, timeout=60, pause=4):
    end, last = time.time() + timeout, None
    while time.time() < end:
        app.el(driver, button).click()
        time.sleep(pause)
        last = app.text_of(driver, field)
        if expected in last:
            return last
    raise AssertionError("{!r} never showed {!r}; last text was {!r}".format(field, expected, last))


@pytest.mark.feature("image_injection")
@pytest.mark.lt_caps(enableImageInjection=True)
def test_image_injection_red_photo(driver):
    media = _need("media")
    _hook(driver, "lambda-image-injection=" + media)        # doc: inject before the camera is opened
    app.open_tile(driver, "camera")
    app.wait_text(driver, "camera_result", "Camera ready", timeout=30)
    app.el(driver, "btn_capture").click()
    app.wait_text(driver, "camera_result", "Photo captured", timeout=30)
    color = app.wait_text(driver, "camera_color", "Main colour: ", timeout=10)
    assert "Red" in color, "the photo is not the injected red image: " + color


@pytest.mark.feature("video_injection")
@pytest.mark.lt_caps(enableVideoInjection=True)
def test_video_injection_green_preview(driver):
    media = _need("media_video")
    _hook(driver, "lambda-video-injection=" + media)        # doc: inject, then open the camera
    app.open_tile(driver, "video_injection")
    app.wait_text(driver, "feature_status", "Camera ready", timeout=30)
    seen = _tap_until_text(driver, "btn_check_preview", "video_preview_color", "Green", timeout=45)
    assert "Green" in seen, "camera does not show the injected green video: " + seen


@pytest.mark.feature("video_injection_record")
@pytest.mark.lt_caps(enableVideoInjection=True)
def test_video_injection_record_clip(driver):
    """Docs only promise the camera SHOWS the injected video; recording it is checked here separately."""
    media = _need("media_video")
    _hook(driver, "lambda-video-injection=" + media)
    app.open_tile(driver, "video_injection")
    app.wait_text(driver, "feature_status", "Camera ready", timeout=30)
    _tap_until_text(driver, "btn_check_preview", "video_preview_color", "Green", timeout=45)
    app.el(driver, "btn_record_video").click()
    app.wait_text(driver, "feature_status", "Video recorded:", timeout=40)
    app.wait_text(driver, "video_color", "Green", timeout=10)


@pytest.mark.feature("audio_injection")
@pytest.mark.lt_caps(enableAudioInjection=True, deviceName=AUDIO_DEVICES, platformVersion=AUDIO_ANDROID)
def test_audio_injection_1khz_tone(driver):
    media = _need("media_audio")
    _hook(driver, "lambda-audio-injection=" + media)        # doc order: inject -> app mic on -> start -> stop
    app.open_tile(driver, "audio_injection")
    app.el(driver, "btn_listen").click()
    app.wait_text(driver, "feature_status", "Listening", timeout=20)
    _hook(driver, "lambda-audio-start")
    try:
        app.wait_text(driver, "audio_detected", "Yes", timeout=30)
        pitch = app.wait_text(driver, "audio_frequency", "Hz", timeout=10)
        hz = float(re.search(r"([\d.]+) Hz", pitch).group(1))
        assert 850 <= hz <= 1150, "expected the 1000 Hz test tone, the mic heard " + pitch
    finally:
        _hook(driver, "lambda-audio-stop")
        app.el(driver, "btn_listen").click()


@pytest.mark.feature("upload_media")
@pytest.mark.lt_caps(uploadMedia=lambda: [m for m in (Run.media("media"), Run.media("media_video"),
                                                      Run.media("media_doc_pdf"), Run.media("media_doc_txt")) if m])
def test_upload_media_shows_in_app(driver):
    _need("media")
    _need("media_video")
    app.open_tile(driver, "files_media")
    found = ""
    end = time.time() + 60
    while time.time() < end:                                 # the media scanner can take a few seconds
        app.el(driver, "btn_scan_files").click()
        app.wait_text(driver, "feature_status", "Found: ", timeout=30)
        found = app.text_of(driver, "files_newest")
        if "testmu_red" in found and "testmu_green" in found:
            break
        time.sleep(5)
    assert "testmu_red" in found, "uploaded image not shown in the app; newest files: " + found
    assert "testmu_green" in found, "uploaded video not shown in the app; newest files: " + found
