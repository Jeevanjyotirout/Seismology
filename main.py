import time, random, logging, traceback
from pathlib import Path
from database import initialize_database, get_pending_events, update_event_status, store_events
from browser import open_browser
from search import extract_event_links
from event_processor import process_event
from excel_reporter import save_excel

START_DATE="2018-02-12"
END_DATE="2022-04-01"
MIN_MAG="5.5"
MAX_MAG="10"
BASE_URL="https://ds.iris.edu/wilber3/find_event"
DOWNLOAD_DIR=Path("Downloaded_Data")
DB_PATH="iris_events.db"
EXCEL_PATH="iris_results.xlsx"
EXCEL_SAVE_EVERY=10

logging.basicConfig(level=logging.INFO,format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("automation.log"),logging.StreamHandler()])
log=logging.getLogger(__name__)

def main():
    DOWNLOAD_DIR.mkdir(parents=True,exist_ok=True)
    initialize_database(DB_PATH)
    driver=None; processed=0
    try:
        driver=open_browser(DOWNLOAD_DIR)
        pending=get_pending_events(DB_PATH)
        if not pending:
            log.info("No pending events -- running search...")
            event_links=extract_event_links(driver,BASE_URL,START_DATE,END_DATE,MIN_MAG,MAX_MAG)
            if not event_links: log.error("No events extracted. Exiting."); return
            store_events(DB_PATH,event_links)
            pending=get_pending_events(DB_PATH)
            log.info("Stored %d events.",len(pending))
        else:
            log.info("Resuming -- %d pending events.",len(pending))
        for idx,event in enumerate(pending,1):
            event_id=event["event_id"]
            log.info("[%d/%d] Processing: %s",idx,len(pending),event_id)
            try:
                result=process_event(driver,event,DOWNLOAD_DIR,DB_PATH)
                log.info("  -> %s",result)
            except Exception as e:
                log.error("  x Error on %s: %s",event_id,e)
                log.debug(traceback.format_exc())
                update_event_status(DB_PATH,event_id,"failed",error=str(e))
                try: driver.title
                except Exception:
                    log.warning("Browser dead -- restarting...")
                    try: driver.quit()
                    except: pass
                    time.sleep(3); driver=open_browser(DOWNLOAD_DIR)
            processed+=1
            if processed%EXCEL_SAVE_EVERY==0: save_excel(DB_PATH,EXCEL_PATH)
            time.sleep(random.uniform(2,4))
    except KeyboardInterrupt:
        log.info("Interrupted. Saving...")
    finally:
        save_excel(DB_PATH,EXCEL_PATH)
        if driver:
            try: driver.quit()
            except: pass
        log.info("Done.")

if __name__=="__main__":
    main()
