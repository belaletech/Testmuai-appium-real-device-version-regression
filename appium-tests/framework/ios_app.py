"""Helpers for the iOS test app QATestApp (bundle id QATestApp).

The app's elements have accessibility ids (Appium "accessibility id"):
  tabs ......... Browser, Home, Live, GPS, More
  Home ......... Camera, QRButton, AvCamera, enterText (message box), buttonText, tapButton, clickButton,
                 capturedImageView (photo taken by Camera / AvCamera)
  Browser ...... urlBox, findButton, BrowserWebView
  GPS .......... "Lat Long" and "Reset" buttons; latitude and longitude are shown as text
  More ......... HamburgerButton (menu: Biometric, Certificates), BluetoothButton, BluetoothStatus,
                 AudioInjectionButton
  Biometric .... FaceIDTouchIDButton, BiometricPassButton, BiometricAuthCheckButton, BiometricResultLabel,
                 BiometricDoneButton
  Certificates . certRefresh, certStatus, certList, CertificatesDoneButton
  Audio ........ audioInjectionStatus, transcriptText, audioToggleButton, audioLogView, AudioInjectionDoneButton
"""
import colorsys
import io
import time

from appium.webdriver.common.appiumby import AppiumBy

from framework.settings import IOS_BUNDLE

TABS = ["Browser", "Home", "Live", "GPS", "More"]


def find(driver, name):
    found = driver.find_elements(AppiumBy.ACCESSIBILITY_ID, name)
    return found[0] if found else None


def el(driver, name, timeout=20):
    """Wait for an element by accessibility id, accepting any permission pop-up on the way."""
    end = time.time() + timeout
    while True:
        e = find(driver, name)
        if e is not None:
            return e
        if time.time() > end:
            raise AssertionError("element '{}' not found".format(name))
        accept_alerts(driver)
        time.sleep(0.5)


def tap(driver, name, timeout=20, pause=1.0):
    """Tap an element. If the screen changes between finding and tapping (stale element), find it again."""
    from selenium.common.exceptions import StaleElementReferenceException
    for attempt in range(3):
        try:
            el(driver, name, timeout).click()
            break
        except StaleElementReferenceException:
            if attempt == 2:
                raise
            time.sleep(1)
    time.sleep(pause)


def text(driver, name, timeout=20):
    e = el(driver, name, timeout)
    return e.get_attribute("value") or e.get_attribute("label") or ""


def wait_text(driver, name, expected, timeout=30):
    """Wait until the element's text contains `expected` (case-insensitive). Returns the text."""
    end = time.time() + timeout
    last = ""
    while time.time() < end:
        try:
            last = text(driver, name, timeout=5)
            if expected.lower() in last.lower():
                return last
        except AssertionError:
            pass
        accept_alerts(driver)
        time.sleep(1)
    raise AssertionError("'{}' never showed '{}'; last text was '{}'".format(name, expected, last))


def alert_buttons(driver):
    try:
        return driver.execute_script("mobile: alert", {"action": "getButtons"}) or []
    except Exception:
        return []


def accept_alerts(driver, prefer=("Allow While Using App", "Allow", "OK", "Close")):
    """Accept iOS permission pop-ups (location, microphone, speech, Bluetooth). Returns the buttons pressed."""
    pressed = []
    for _ in range(4):
        buttons = alert_buttons(driver)
        if not buttons:
            break
        pick = next((b for b in prefer if b in buttons), buttons[-1])
        try:
            driver.execute_script("mobile: alert", {"action": "accept", "buttonLabel": pick})
        except Exception:
            break
        pressed.append(pick)
        time.sleep(1.5)
    return pressed


def open_tab(driver, name):
    accept_alerts(driver)          # a pop-up (e.g. location) would swallow the tap
    tap(driver, name, pause=1.5)
    accept_alerts(driver)


def open_more_menu(driver, item):
    """More tab -> menu button -> Biometric or Certificates."""
    open_tab(driver, "More")
    tap(driver, "HamburgerButton")
    end = time.time() + 10
    while item not in alert_buttons(driver):
        if time.time() > end:
            raise AssertionError("menu item '{}' not shown".format(item))
        time.sleep(0.5)
    driver.execute_script("mobile: alert", {"action": "accept", "buttonLabel": item})
    time.sleep(1.5)


def restart_app(driver):
    try:
        driver.terminate_app(IOS_BUNDLE)
    except Exception:
        pass
    driver.activate_app(IOS_BUNDLE)
    time.sleep(2)


def hook(driver, script):
    """Run a TestMu AI lambda-* hook. A 403 means its capability is not enabled."""
    try:
        result = driver.execute_script(script)
    except Exception as e:
        if "403" in str(e) or "orbidden" in str(e):
            raise AssertionError("{} refused (403): the capability is not enabled".format(script.split("=")[0]))
        raise
    print("hook {} -> {!r}".format(script, result))
    return result


def colour_name(r, g, b):
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    if v < 0.2:
        return "Black"
    if s < 0.2:
        return "White" if v > 0.8 else "Grey"
    deg = h * 360
    for limit, name in ((20, "Red"), (45, "Orange"), (70, "Yellow"), (170, "Green"), (200, "Cyan"),
                        (260, "Blue"), (300, "Purple"), (340, "Pink")):
        if deg < limit:
            return name
    return "Red"


def main_colour(png_bytes):
    """Main non-white colour of a picture (the app shows the photo on a white card)."""
    from PIL import Image
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB").resize((40, 40))
    counts = {}
    for px in img.getdata():
        n = colour_name(*px)
        counts[n] = counts.get(n, 0) + 1
    counts.pop("White", None)
    return max(counts, key=counts.get) if counts else "White"


def page_texts(driver):
    """All visible text on screen (labels and values), joined by spaces."""
    import xml.etree.ElementTree as ET
    out = []
    for node in ET.fromstring(driver.page_source.encode("utf-8")).iter():
        for key in ("label", "value", "name"):
            v = node.attrib.get(key)
            if v and v not in out:
                out.append(v)
    return " ".join(out)
