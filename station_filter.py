import time, logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support.select import Select
from js_helpers import js_set_by_css, click_xpath, safe_click

log = logging.getLogger(__name__)
TARGET_STATIONS = {"BN06","BN07","BN08","BS01","BS02"}
XPATH_APPLY   = "//button[contains(.,'Apply')]|//button[contains(.,'Filter')]"
XPATH_NONE    = "//button[contains(.,'None')]|//a[contains(.,'None')]"
XPATH_REQUEST = "//button[contains(.,'Request Data')]|//a[contains(.,'Request Data')]"
XPATH_SUBMIT_FORM = "//button[contains(.,'Submit')]|//input[@type='submit']|//button[contains(.,'OK')]"

def apply_station_filter(driver):
    time.sleep(1)
    pairs = [
        ("input[name='network']", "XR"),
        ("input[name='channel']", "?H?"),
        ("input[name='distMin']", "30"),
        ("input[name='distMax']", "95"),
    ]
    for sel, val in pairs:
        js_set_by_css(driver, sel, val, retries=3)
    click_xpath(driver, XPATH_APPLY, timeout=10)
    time.sleep(1.5)
    return True

def detect_target_stations(driver):
    found = {}
    try:
        WebDriverWait(driver,15).until(EC.presence_of_element_located((By.CSS_SELECTOR,"table tr td")))
        rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
        for row in rows:
            text = row.text.upper()
            for s in TARGET_STATIONS:
                if s in text: found[s] = True
    except Exception as e:
        log.warning("detect_target_stations: %s", e)
    log.info("Stations found: %s", list(found.keys()))
    return found

def select_target_stations(driver, found_stations):
    click_xpath(driver, XPATH_NONE, timeout=8)
    time.sleep(0.5)
    for station in found_stations:
        try:
            rows = driver.find_elements(By.CSS_SELECTOR, "table tr")
            for row in rows:
                if station.upper() in row.text.upper():
                    try:
                        cb = row.find_element(By.CSS_SELECTOR, "input[type='checkbox']")
                        if not cb.is_selected(): safe_click(driver, cb)
                    except Exception:
                        safe_click(driver, row)
                    break
        except Exception as e:
            log.warning("select_station %s: %s", station, e)
    time.sleep(0.5)

def submit_data_request(driver, request_name):
    log.info("Requesting data: %s", request_name)
    if not click_xpath(driver, XPATH_REQUEST, timeout=10):
        log.error("Cannot click Request Data"); return False
    time.sleep(2)
    _fill_request_form(driver, request_name)
    if not click_xpath(driver, XPATH_SUBMIT_FORM, timeout=10):
        log.error("Cannot submit request form"); return False
    time.sleep(1)
    return True

def _fill_request_form(driver, request_name):
    pairs = [
        ("input[name*='pre']",   "1"),
        ("input[name*='post']",  "10"),
        ("input[name*='label']", request_name),
        ("input[name*='name']",  request_name),
    ]
    for sel, val in pairs:
        js_set_by_css(driver, sel, val, retries=2)
    _pick_option(driver, "select[name*='format']", "sac", "SAC")
    _pick_option(driver, "select[name*='bundle']", "tar", "TAR")

def _pick_option(driver, css, *vals):
    try:
        el = WebDriverWait(driver,5).until(EC.presence_of_element_located((By.CSS_SELECTOR, css)))
        sel_obj = Select(el)
        for opt in sel_obj.options:
            if any(v.lower() in opt.text.lower() or v.lower() in (opt.get_attribute("value") or "").lower() for v in vals):
                sel_obj.select_by_visible_text(opt.text)
                return True
    except Exception: pass
    return False