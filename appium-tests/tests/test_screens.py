"""UI checks for the TestMu AI feature screens: each screen shows on the UI that its feature works.

These tests need no special capability, so they run everywhere (local, real, virtual).
Tests that turn on a TestMu AI capability (language, timezone, geoLocation, injection, ...) can build
on the same ids: the screens show the values those capabilities change.
"""
import re
import time

import pytest

from framework import app


def status(driver):
    return app.text_of(driver, "feature_status")


@pytest.mark.feature("language")
def test_language_screen(driver):
    app.open_tile(driver, "language")
    tag = app.text_of(driver, "lang_tag")
    assert re.match(r"^[a-z]{2,3}(-[A-Za-z0-9]+)*$", tag), tag
    assert status(driver) == "Locale: " + tag
    assert app.text_of(driver, "lang_code") == tag.split("-")[0]
    assert app.text_of(driver, "lang_greeting") not in ("", "-")


@pytest.mark.feature("timezone")
def test_timezone_screen(driver):
    app.open_tile(driver, "timezone")
    offset = app.text_of(driver, "tz_offset")
    assert re.match(r"^UTC[+-]\d{2}:\d{2}$", offset), offset
    zone = app.text_of(driver, "tz_id")
    app.wait_text(driver, "feature_status", "Timezone: {} ({})".format(zone, offset))
    assert re.match(r"^\d{2}:\d{2}:\d{2}$", app.text_of(driver, "tz_utc_time"))


@pytest.mark.feature("date_time")
def test_date_time_screen_matches_device(driver):
    app.open_tile(driver, "date_time")
    device_date = driver.get_device_time("YYYY-MM-DD")
    assert app.text_of(driver, "dt_date") == device_date
    assert app.text_of(driver, "dt_format") in ("12-hour", "24-hour")
    epoch = int(app.text_of(driver, "dt_epoch"))
    time.sleep(2)
    assert int(app.text_of(driver, "dt_epoch")) > epoch, "clock is not ticking"


@pytest.mark.feature("ip_geolocation")
def test_ip_geolocation_screen(driver):
    app.open_tile(driver, "ip_geolocation")
    text = app.wait_text(driver, "feature_status", "Country: ", timeout=45)
    code = text.split(": ")[1]
    assert re.match(r"^[A-Z]{2}$", code), text
    assert "({})".format(code) in app.text_of(driver, "ip_country")
    assert re.match(r"^[0-9a-fA-F:.]+$", app.text_of(driver, "ip_address"))


@pytest.mark.feature("custom_headers")
def test_custom_headers_screen(driver):
    app.open_tile(driver, "custom_headers")
    app.el(driver, "btn_headers_native").click()
    app.wait_text(driver, "feature_status", "Server got", timeout=45)
    agent = app.acc(driver, "header_user-agent").text
    assert "TestMuFeatureLab/" in agent, agent


@pytest.mark.feature("dark_mode")
def test_dark_mode_screen(driver):
    app.open_tile(driver, "dark_mode")
    theme = app.text_of(driver, "dm_app_theme")
    assert theme in ("Dark", "Light")
    assert status(driver) == "Dark mode: " + ("ON" if theme == "Dark" else "OFF")
    assert app.text_of(driver, "dm_app_mode") == "Follows system"


@pytest.mark.feature("secure_screen")
def test_secure_screen_toggle(driver):
    app.open_tile(driver, "secure_screen")
    assert status(driver) == "Secure mode: ON"
    assert app.text_of(driver, "secure_mode") == "ON"
    app.el(driver, "secure_toggle").click()
    app.wait_text(driver, "feature_status", "Secure mode: OFF")
    assert app.text_of(driver, "secure_mode") == "OFF"


@pytest.mark.feature("performance")
def test_performance_screen(driver):
    app.open_tile(driver, "performance")
    app.wait_text(driver, "feature_status", "FPS ")
    time.sleep(3)
    assert int(app.text_of(driver, "perf_fps")) > 0
    assert re.match(r"^\d+ MB$", app.text_of(driver, "perf_memory"))
    app.el(driver, "btn_alloc_memory").click()
    app.wait_text(driver, "perf_load", "Holding 50 MB")
    app.el(driver, "btn_free_memory").click()
    app.wait_text(driver, "perf_load", "Memory freed")


@pytest.mark.feature("adb")
def test_adb_screen_shows_input_and_keys(driver):
    app.open_tile(driver, "adb")
    app.el(driver, "adb_input").send_keys("hello adb")
    if driver.is_keyboard_shown():
        driver.hide_keyboard()  # the keyboard covers the rows below
    app.wait_text(driver, "adb_typed", "hello adb")
    driver.press_keycode(25)  # volume down
    app.wait_text(driver, "adb_last_key", "KEYCODE_VOLUME_DOWN")


@pytest.mark.feature("files_media")
def test_files_media_screen(driver):
    app.open_tile(driver, "files_media")
    app.el(driver, "btn_scan_files").click()
    text = app.wait_text(driver, "feature_status", "Found: ", timeout=30)
    assert re.match(r"^Found: \d+ images · \d+ videos · \d+ audio · \d+ files$", text), text


@pytest.mark.feature("video_injection")
def test_video_screen_records_clip(driver):
    app.open_tile(driver, "video_injection")
    app.wait_text(driver, "feature_status", "Camera ready", timeout=30)
    app.el(driver, "btn_record_video").click()
    text = app.wait_text(driver, "feature_status", "Video recorded:", timeout=40)
    assert re.search(r"\d+x\d+", text), text
    app.el(driver, "video_frame")


@pytest.mark.feature("audio_injection")
def test_audio_screen_listens(driver):
    app.open_tile(driver, "audio_injection")
    app.el(driver, "btn_listen").click()
    app.wait_text(driver, "audio_level", "dBFS", timeout=20)
    app.el(driver, "btn_listen").click()
