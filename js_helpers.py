"""React-safe JS helpers for Selenium."""
import time, logging
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import (
    StaleElementReferenceException, ElementClickInterceptedException
)

log = logging.getLogger(__name__)

_JS_SET = """
var el=arguments[0], val=arguments[1];
var setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
setter.call(el, val);
el.dispatchEvent(new Event('input',  {bubbles:true}));
el.dispatchEvent(new Event('change', {bubbles:true}));
"""

def js_set_value(driver, element, value):
    try:
        driver.execute_script(_JS_SET, element, str(value))
        time.sleep(0.25)
        return element.get_attribute('value') == str(value)
    except Exception as e:
        log.warning('js_set_value failed: %s', e)
        return False

def js_set_by_css(driver, css, value, retries=3):
    for i in range(1, retries+1):
        try:
            el = WebDriverWait(driver,10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, css)))
            if js_set_value(driver, el, value):
                return True
            log.warning('retry %d/%d setting %s=%s', i, retries, css, value)
            time.sleep(0.5)
        except Exception as e:
            log.warning('js_set_by_css attempt %d: %s', i, e)
            time.sleep(0.5)
    return False

def safe_click(driver, element, retries=3):
    for i in range(1, retries+1):
        try:
            element.click(); return True
        except ElementClickInterceptedException:
            try:
                driver.execute_script('arguments[0].click();', element)
                return True
            except Exception as e:
                log.warning('JS click attempt %d failed: %s', i, e)
        except StaleElementReferenceException:
            return False
        except Exception as e:
            log.warning('click attempt %d: %s', i, e)
        time.sleep(0.3)
    return False

def click_css(driver, css, timeout=10, retries=3):
    for i in range(1, retries+1):
        try:
            el = WebDriverWait(driver,timeout).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, css)))
            if safe_click(driver, el): return True
        except Exception as e:
            log.warning('click_css attempt %d: %s', i, e)
            time.sleep(0.5)
    return False

def click_xpath(driver, xpath, timeout=10, retries=3):
    for i in range(1, retries+1):
        try:
            el = WebDriverWait(driver,timeout).until(
                EC.element_to_be_clickable((By.XPATH, xpath)))
            if safe_click(driver, el): return True
        except Exception as e:
            log.warning('click_xpath attempt %d: %s', i, e)
            time.sleep(0.5)
    return False

def wait_for(driver, by, sel, timeout=15):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((by, sel)))
