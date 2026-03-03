import time, logging, shutil
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from js_helpers import click_xpath

log = logging.getLogger(__name__)

XPATH_TRACK    = "//a[contains(.,'Track')]|//button[contains(.,'Track')]"
XPATH_DOWNLOAD = "//a[contains(.,'Download')]|//button[contains(.,'Download Data')]"
POLL_INTERVAL  = 15
TIMEOUT_SECS   = 600   # 10 minutes


def poll_request_status(driver):
    log.info("Tracking request status...")
    if not click_xpath(driver, XPATH_TRACK, timeout=10):
        log.warning("Could not click Track Request Progress")

    start = time.time()
    while time.time() - start < TIMEOUT_SECS:
        try:
            page_text = driver.find_element(By.TAG_NAME, "body").text
            if any(kw in page_text for kw in ["100%", "Completed", "Success", "complete"]):
                log.info("Request complete!")
                return True
            if any(kw in page_text for kw in ["Error", "Failed", "failure"]):
                log.error("Request failed per page text")
                return False
        except Exception as e:
            log.warning("poll error: %s", e)
        log.debug("Waiting %ds for request to complete...", POLL_INTERVAL)
        time.sleep(POLL_INTERVAL)
        try:
            driver.refresh()
            time.sleep(2)
        except Exception:
            pass

    log.error("Request timed out after %ds", TIMEOUT_SECS)
    return False


def trigger_download(driver):
    log.info("Triggering download...")
    if not click_xpath(driver, XPATH_DOWNLOAD, timeout=10):
        log.error("Could not click Download Data")
        return False
    return True


def wait_for_download(download_dir, timeout=300):
    download_dir = Path(download_dir)
    log.info("Waiting for download to complete in %s...", download_dir)
    start = time.time()

    while time.time() - start < timeout:
        time.sleep(3)
        # Check for .tar files that are not partial downloads
        tar_files = list(download_dir.glob("*.tar"))
        crdownload = list(download_dir.glob("*.crdownload")) + list(download_dir.glob("*.part"))

        if tar_files and not crdownload:
            # Verify file size is stable (not still writing)
            newest = max(tar_files, key=lambda f: f.stat().st_mtime)
            size1 = newest.stat().st_size
            time.sleep(3)
            size2 = newest.stat().st_size
            time.sleep(3)
            size3 = newest.stat().st_size
            if size1 == size2 == size3 and size1 > 0:
                log.info("Download complete: %s (%d bytes)", newest.name, size1)
                return newest

    log.error("Download timed out after %ds", timeout)
    return None


def move_archive(tar_path, download_dir, event_time):
    tar_path = Path(tar_path)
    download_dir = Path(download_dir)

    # Determine year from event_time string like "2020-03-15T..."
    year = "unknown"
    if event_time:
        try:
            year = str(event_time)[:4]
        except Exception:
            pass

    year_dir = download_dir / year
    year_dir.mkdir(parents=True, exist_ok=True)

    dest = year_dir / tar_path.name
    if dest.exists():
        dest = year_dir / (tar_path.stem + "_dup" + tar_path.suffix)

    shutil.move(str(tar_path), str(dest))
    log.info("Moved archive to %s", dest)
    return str(dest)