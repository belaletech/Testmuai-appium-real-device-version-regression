"""App launch, locators, login form, keyboard, toast, alert, About screen."""
import re

import pytest
from appium.webdriver.common.appiumby import AppiumBy

from framework import app


@pytest.mark.feature("launch")
def test_app_launch_home_screen(driver):
    app.wait_home(driver)
    assert app.text_of(driver, "home_app_name") == "TestMu Feature Lab"
    assert re.match(r"\d+ features", app.text_of(driver, "home_feature_count"))
    app.acc(driver, "tile_login")
    app.acc(driver, "chip_all")


@pytest.mark.feature("locators")
def test_locator_strategies(driver):
    app.wait_home(driver)
    found = {
        "id": driver.find_element(AppiumBy.ID, app.rid("home_app_name")),
        "accessibility id": driver.find_element(AppiumBy.ACCESSIBILITY_ID, "home_app_name"),
        "xpath": driver.find_element(AppiumBy.XPATH, '//*[@content-desc="home_app_name"]'),
        "uiautomator": driver.find_element(
            AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("TestMu Feature Lab")'),
        "class name": driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.TextView")[0],
    }
    for how in ("id", "accessibility id", "xpath", "uiautomator"):
        assert found[how].text == "TestMu Feature Lab", how
    assert found["class name"] is not None


@pytest.mark.feature("login")
def test_login_valid(driver):
    app.open_tile(driver, "login")
    app.el(driver, "input_username").send_keys("admin")
    app.el(driver, "input_password").send_keys("admin123")
    app.el(driver, "btn_login").click()
    app.wait_text(driver, "login_result", "Welcome, admin!")


@pytest.mark.feature("login")
def test_login_invalid(driver):
    app.open_tile(driver, "login")
    app.el(driver, "input_username").send_keys("admin")
    app.el(driver, "input_password").send_keys("wrong")
    app.el(driver, "btn_login").click()
    app.wait_text(driver, "login_result", "Invalid username or password")


@pytest.mark.feature("keyboard")
def test_keyboard_hide(driver):
    app.open_tile(driver, "login")
    field = app.el(driver, "input_username")
    field.click()
    field.send_keys("typing")
    try:
        driver.hide_keyboard()
    except Exception:
        pass  # some versions throw when no soft keyboard is up; the check below is what matters
    assert driver.is_keyboard_shown() is False
    assert field.text == "typing"


@pytest.mark.feature("toast")
def test_toast_message(driver):
    app.open_tile(driver, "toast")
    app.el(driver, "btn_show_toast").click()
    toast = app.wait(driver, 10).until(
        lambda d: d.find_element(AppiumBy.XPATH, "//android.widget.Toast[1]"))
    assert "Hello from TestMu Feature Lab toast" in toast.text


@pytest.mark.feature("alert")
def test_alert_accept(driver):
    app.open_tile(driver, "alert")
    app.el(driver, "btn_show_alert").click()
    app.wait(driver).until(lambda d: d.find_element(AppiumBy.ID, "android:id/button1")).click()
    app.wait_text(driver, "alert_result", "You pressed OK")


@pytest.mark.feature("alert")
def test_alert_dismiss(driver):
    app.open_tile(driver, "alert")
    app.el(driver, "btn_show_alert").click()
    app.wait(driver).until(lambda d: d.find_element(AppiumBy.ID, "android:id/button2")).click()
    app.wait_text(driver, "alert_result", "You pressed Cancel")


@pytest.mark.feature("about")
def test_about_screen(driver):
    app.open_tile(driver, "about")
    assert app.text_of(driver, "about_app_name") == "TestMu Feature Lab"
    assert re.match(r"Version \d+\.\d+\.\d+ \(\d+\)", app.text_of(driver, "about_version"))
    assert app.acc(driver, "about_developer").text == "Belal Ahmad"
    assert app.acc(driver, "about_github").text == "github.com/belaletech"
    assert app.acc(driver, "about_repo").text == "belaletech/-TestMu-Feature-Lab-apk"
    assert app.acc(driver, "about_tests_repo").text == "belaletech/Testmuai-appium-real-device-version-regression"
    assert app.acc(driver, "about_linkedin").text == "in/belaletech"
    assert app.text_of(driver, "about_built_for") == \
        "Built for TestMu AI (formerly LambdaTest) Appium version regression"
