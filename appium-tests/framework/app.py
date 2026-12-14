"""Small helpers for the TestMu Feature Lab app. Every element has a clear resource-id."""
from appium.webdriver.common.appiumby import AppiumBy
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from framework.settings import APP_PACKAGE

DEFAULT_WAIT = 20


def rid(name):
    return "{}:id/{}".format(APP_PACKAGE, name)


def wait(driver, timeout=DEFAULT_WAIT):
    return WebDriverWait(driver, timeout, poll_frequency=0.5)


def el(driver, name, timeout=DEFAULT_WAIT):
    """Wait for an element by its resource-id name (e.g. 'btn_login')."""
    return wait(driver, timeout).until(EC.presence_of_element_located((AppiumBy.ID, rid(name))))


def text_of(driver, name, timeout=DEFAULT_WAIT):
    return el(driver, name, timeout).text


def wait_text(driver, name, expected, timeout=DEFAULT_WAIT, contains=True):
    """Wait until element text contains (or equals) expected. Returns the final text."""
    last = {"text": None}

    def check(d):
        try:
            last["text"] = d.find_element(AppiumBy.ID, rid(name)).text
        except Exception:
            return False
        return expected in last["text"] if contains else last["text"] == expected

    try:
        wait(driver, timeout).until(check)
    except Exception:
        raise AssertionError("{!r} never showed {!r}; last text was {!r}".format(name, expected, last["text"]))
    return last["text"]


def acc(driver, desc, timeout=DEFAULT_WAIT):
    """Wait for an element by content-desc (accessibility id), e.g. 'tile_login'."""
    return wait(driver, timeout).until(EC.presence_of_element_located((AppiumBy.ACCESSIBILITY_ID, desc)))


def wait_home(driver):
    """App opens on the splash screen, then the home screen (feature cards)."""
    return el(driver, "feature_list", 30)


def open_tile(driver, feature_id):
    """Scroll the feature list to card 'tile_<feature_id>' and tap it."""
    wait_home(driver)
    desc = "tile_" + feature_id
    selector = ('new UiScrollable(new UiSelector().resourceId("{}"))'
                '.scrollIntoView(new UiSelector().description("{}"))'.format(rid("feature_list"), desc))
    try:
        driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, selector)
    except Exception:
        pass  # already visible
    acc(driver, desc).click()


def center(element):
    r = element.rect
    return int(r["x"] + r["width"] / 2), int(r["y"] + r["height"] / 2)
