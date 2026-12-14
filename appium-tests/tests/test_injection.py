"""TestMu AI image, video and audio injection, and uploadMedia, checked on the app's UI.

Flow for every injection test:
  1. Upload the media with the TestMu AI media API -> lt://MEDIA id.
     run_matrix.py does this at the start of each run (python upload_app.py --media-kit does it by hand).
  2. Start the session with the feature's capability on (enableImageInjection / enableVideoInjection /
     enableAudioInjection) AND the uploaded id in the "media" capability, so the session shows its media id.
     The hook answers 403 when the capability is not on, so a hook that works proves it.
  3. Open the camera (or the mic) in the app.
  4. Right there, trigger the injection hook with the media id.
     (Video: the camera keeps the old feed until it is triggered again, so the test taps "Restart camera".)
  5. Check on screen that the app got the injected media:
       image -> the photo's main colour is Red   (testmu_red.png)
       video -> the camera shows Green           (testmu_green.mp4)
       audio -> the mic hears about 1000 Hz      (testmu_tone_1khz.wav)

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

# Devices on the audio injection doc's list. TestMu AI refuses a version regex for audio, so Android 14:
# Galaxy S23 (14), Galaxy S24 (14) and Pixel 8 (14) are listed.
AUDIO_DEVICES = "Galaxy S23|Galaxy S24|Pixel 8"
AUDIO_ANDROID = "14"


def _media(key):
    url = Run.media(key)
    if not url:
        pytest.skip("No uploaded media id for {} - run: python upload_app.py --media-kit".format(key))
    return url


def _hook(driver, script):
    """Run a lambda-* hook. The docs say a hook answers 403 when its capability is not enabled."""
    try:
        result = driver.execute_script(script)
    except Exception as e:
        text = str(e)
        if "403" in text or "orbidden" in text:
            raise AssertionError("{} refused (403): the capability is not enabled for this session/account"
                                 .format(script.split("=")[0]))
        raise
    print("hook {} -> {!r}".format(script, result))
    return result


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
@pytest.mark.lt_caps(enableImageInjection=True, media=lambda: Run.media("media"))
def test_image_injection_red_photo(driver):
    media = _media("media")
    app.open_tile(driver, "camera")
    app.wait_text(driver, "camera_result", "Camera ready", timeout=30)      # camera is open
    _hook(driver, "lambda-image-injection=" + media)                       # inject right here
    time.sleep(3)
    app.el(driver, "btn_capture").click()
    app.wait_text(driver, "camera_result", "Photo captured", timeout=30)
    color = app.wait_text(driver, "camera_color", "Main colour: ", timeout=10)
    assert "Red" in color, "the photo is not the injected red image: " + color


@pytest.mark.feature("video_injection")
@pytest.mark.lt_caps(enableVideoInjection=True, media=lambda: Run.media("media_video"))
def test_video_injection_green_preview(driver):
    media = _media("media_video")
    app.open_tile(driver, "video_injection")
    app.wait_text(driver, "feature_status", "Camera ready", timeout=30)    # camera is open
    _hook(driver, "lambda-video-injection=" + media)                       # inject right here
    # Doc flow is "inject, then trigger the camera": restart the camera so it picks up the injected video.
    app.el(driver, "btn_restart_camera").click()
    app.wait_text(driver, "feature_status", "restarted", timeout=30)
    seen = _tap_until_text(driver, "btn_check_preview", "video_preview_color", "Green", timeout=60)
    assert "Green" in seen, "the camera does not show the injected green video: " + seen


@pytest.mark.feature("video_injection_record")
@pytest.mark.lt_caps(enableVideoInjection=True, media=lambda: Run.media("media_video"))
def test_video_injection_record_clip(driver):
    """The docs only promise the camera SHOWS the injected video; recording it is checked separately."""
    media = _media("media_video")
    app.open_tile(driver, "video_injection")
    app.wait_text(driver, "feature_status", "Camera ready", timeout=30)
    _hook(driver, "lambda-video-injection=" + media)
    app.el(driver, "btn_restart_camera").click()
    app.wait_text(driver, "feature_status", "restarted", timeout=30)
    _tap_until_text(driver, "btn_check_preview", "video_preview_color", "Green", timeout=60)
    app.el(driver, "btn_record_video").click()
    app.wait_text(driver, "feature_status", "Video recorded:", timeout=40)
    app.wait_text(driver, "video_color", "Green", timeout=10)


@pytest.mark.feature("audio_injection")
@pytest.mark.lt_caps(enableAudioInjection=True, media=lambda: Run.media("media_audio"),
                     deviceName=AUDIO_DEVICES, platformVersion=AUDIO_ANDROID)
def test_audio_injection_1khz_tone(driver):
    media = _media("media_audio")
    app.open_tile(driver, "audio_injection")
    app.el(driver, "btn_listen").click()
    app.wait_text(driver, "feature_status", "Listening", timeout=20)       # mic is open
    _hook(driver, "lambda-audio-injection=" + media)                       # inject right here
    _hook(driver, "lambda-audio-start")                                    # play it into the mic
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
    """uploadMedia is a start-of-session capability (doc): the files are on the device when the app opens."""
    _media("media")
    _media("media_video")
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
