import time, logging, uuid
from browser import safe_get
from station_filter import apply_station_filter, detect_target_stations, select_target_stations, submit_data_request
from downloader import poll_request_status, trigger_download, wait_for_download, move_archive
from database import update_event_status
log = logging.getLogger(__name__)
def process_event(driver, event, download_dir, db_path):
    event_id=event['event_id']; event_url=event['event_url']; event_time=event.get('event_time') or ''
    safe_get(driver, event_url); time.sleep(1.5)
    apply_station_filter(driver)
    found_stations = detect_target_stations(driver)
    if not found_stations:
        log.info('Event %s: DNA', event_id)
        update_event_status(db_path, event_id, 'dna', station_flags={}); return 'dna'
    select_target_stations(driver, found_stations)
    rname = 'iris_{}_{}'.format(event_id, uuid.uuid4().hex[:8])
    if not submit_data_request(driver, rname):
        update_event_status(db_path, event_id, 'failed', station_flags=found_stations, error='submission failed'); return 'failed'
    if not poll_request_status(driver):
        update_event_status(db_path, event_id, 'failed', station_flags=found_stations, error='poll timeout'); return 'failed'
    if not trigger_download(driver):
        update_event_status(db_path, event_id, 'failed', station_flags=found_stations, error='download trigger'); return 'failed'
    tar_path = wait_for_download(download_dir, timeout=300)
    if not tar_path:
        update_event_status(db_path, event_id, 'failed', station_flags=found_stations, error='download timeout'); return 'failed'
    archive_path = move_archive(tar_path, download_dir, event_time)
    update_event_status(db_path, event_id, 'done', station_flags=found_stations, archive_path=archive_path)
    log.info('Event %s DONE -> %s', event_id, archive_path); return 'done'