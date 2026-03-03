import time, logging, re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from js_helpers import js_set_by_css, click_xpath, safe_click, js_set_value
log = logging.getLogger(__name__)
XPATH_SUBMIT = "//button[contains(.,'Get Events')] | //input[@value='Get Events']"
def extract_event_links(driver, base_url, start_date, end_date, min_mag, max_mag):
    from browser import safe_get
    safe_get(driver, base_url)
    time.sleep(1.5)
    _fill_form(driver, start_date, end_date, min_mag, max_mag)
    time.sleep(0.5)
    if not click_xpath(driver, XPATH_SUBMIT, timeout=15):
        log.error("Cannot click Get Events"); return []
    try:
        WebDriverWait(driver, 90).until(EC.presence_of_element_located((By.CSS_SELECTOR, "table tr td a")))
    except TimeoutException:
        log.error("Event table did not appear"); return []
    time.sleep(1)
    events = _scrape_all_pages(driver)
    log.info("Total events extracted: %d", len(events))
    return events
def _fill_form(driver, start_date, end_date, min_mag, max_mag):
    nsel = "input[name='starttime']"
    js_set_by_css(driver, nsel, start_date, retries=3)
    nsel = "input[name='endtime']"
    js_set_by_css(driver, nsel, end_date, retries=3)
    nsel = "input[name='minmag']"
    js_set_by_css(driver, nsel, min_mag, retries=3)
    nsel = "input[name='maxmag']"
    js_set_by_css(driver, nsel, max_mag, retries=3)
    try:
        inputs = [el for el in driver.find_elements(By.CSS_SELECTOR, "input:not([type='hidden'])") if el.is_displayed()]
        if len(inputs) >= 4:
            for el, val in zip(inputs[:4], [start_date, end_date, min_mag, max_mag]):
                js_set_value(driver, el, val)
    except Exception as e:
        log.warning("Positional fallback: %s", e)
def _scrape_all_pages(driver):
    events, page = [], 1
    while True:
        time.sleep(0.5)
        try:
            rows = driver.find_elements(By.CSS_SELECTOR, "table tr td a[href]")
        except Exception as e:
            log.error("Row find: %s", e); break
        seen = {e["event_url"] for e in events}
        added = 0
        for row in rows:
            try:
                href = row.get_attribute("href") or ""
                if not href or href in seen: continue
                eid = _extract_id(href)
                if not eid: continue
                ev_time, mag = _row_meta(row)
                events.append({"event_id": eid, "event_url": href, "event_time": ev_time, "magnitude": mag})
                seen.add(href); added += 1
            except Exception: pass
        log.info("Page %d: +%d (total=%d)", page, added, len(events))
        if not _next_page(driver): break
        page += 1
        if page > 200: break
    return events
def _extract_id(href):
    for pat in [r"/pick_event/([^/?#]+)", r"eventid=([^&]+)", r"/events?/([^/?#]+)"]:
        m = re.search(pat, href, re.IGNORECASE)
        if m: return m.group(1)
    parts = href.rstrip("/").split("/")
    if parts and re.match(r"^[0-9]{6,}", parts[-1]): return parts[-1]
    return None
def _row_meta(anchor):
    ev_time = mag = None
    try:
        tr = anchor.find_element(By.XPATH, "./ancestor::tr[1]")
        cells = [c.text.strip() for c in tr.find_elements(By.TAG_NAME, "td")]
        for t in cells:
            if re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", t) and not ev_time: ev_time = t
            m = re.match(r"^([0-9]\.[0-9]+)$", t)
            if m and not mag:
                try: mag = float(m.group(1))
                except: pass
    except: pass
    return ev_time, mag
def _next_page(driver):
    try:
        btn = driver.find_element(By.XPATH, "//a[contains(.,'Next')]")
        if btn.is_displayed() and btn.is_enabled():
            safe_click(driver, btn); time.sleep(1.5); return True
    except: pass
    return False