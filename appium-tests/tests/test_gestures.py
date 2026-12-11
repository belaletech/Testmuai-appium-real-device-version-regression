"""Scroll, swipe, long press, drag and drop (W3C actions)."""
import pytest
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.common.actions import interaction
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput

from framework import app


def _touch(driver):
    actions = ActionBuilder(driver, mouse=PointerInput(interaction.POINTER_TOUCH, "finger"))
    return actions, actions.pointer_action


@pytest.mark.feature("gestures_scroll")
def test_scroll_to_item(driver):
    app.open_tile(driver, "gestures")
    item = driver.find_element(
        AppiumBy.ANDROID_UIAUTOMATOR,
        'new UiScrollable(new UiSelector().resourceId("{}")).scrollIntoView('
        'new UiSelector().text("Item 80"))'.format(app.rid("gesture_list")))
    item.click()
    app.wait_text(driver, "gesture_result", "Clicked Item 80")


@pytest.mark.feature("gestures_swipe")
def test_swipe_list(driver):
    app.open_tile(driver, "gestures")
    lst = app.el(driver, "gesture_list")
    r = lst.rect
    x = r["x"] + r["width"] // 2
    actions, finger = _touch(driver)
    finger.move_to_location(x, r["y"] + int(r["height"] * 0.85))
    finger.pointer_down()
    finger.pause(0.2)
    finger.move_to_location(x, r["y"] + int(r["height"] * 0.15))
    finger.release()
    actions.perform()
    visible = [e.text for e in lst.find_elements(AppiumBy.CLASS_NAME, "android.widget.TextView")]
    assert "Item 1" not in visible, "list did not move: {}".format(visible[:3])


@pytest.mark.feature("gestures_long_press")
def test_long_press(driver):
    app.open_tile(driver, "gestures")
    x, y = app.center(app.el(driver, "long_press_target"))
    actions, finger = _touch(driver)
    finger.move_to_location(x, y)
    finger.pointer_down()
    finger.pause(2)
    finger.release()
    actions.perform()
    app.wait_text(driver, "gesture_result", "Long press detected")


@pytest.mark.feature("gestures_drag")
def test_drag_and_drop(driver):
    app.open_tile(driver, "gestures")
    sx, sy = app.center(app.el(driver, "drag_source"))
    tx, ty = app.center(app.el(driver, "drop_target"))
    actions, finger = _touch(driver)
    finger.move_to_location(sx, sy)
    finger.pointer_down()
    finger.pause(0.5)
    for i in range(1, 6):
        finger.move_to_location(sx + (tx - sx) * i // 5, sy + (ty - sy) * i // 5)
    finger.release()
    actions.perform()
    app.wait_text(driver, "gesture_result", "Dropped on target")
