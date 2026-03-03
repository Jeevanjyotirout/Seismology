# IRIS Wilber3 Automation System

Industrial-grade Selenium automation for downloading seismic waveform data.

## Quick Start



## Architecture

| Module | Purpose |
|--------|---------|
| main.py | Entry point, resume loop, crash recovery |
| browser.py | Chrome factory with download prefs |
| database.py | SQLite resume/state tracking |
| search.py | Search form fill + event URL extraction |
| js_helpers.py | React-safe JS injection + click helpers |
| station_filter.py | Station filter, selection, request submission |
| downloader.py | Poll status, trigger download, move archive |
| event_processor.py | Per-event orchestration |
| excel_reporter.py | Color-coded Excel output |

## Key Engineering Decisions

1. **React-safe input**: Uses native setter trick + input/change events
2. **No driver.back()**: Navigates directly via driver.get(url)
3. **No stale elements**: All DOM queries re-fetched inside loops
4. **Explicit waits only**: Zero blind time.sleep except micro-delays
5. **DB resume**: Restarts from pending/failed, skips done/dna
6. **Download stability**: 3x size-check before accepting file
7. **Browser recovery**: Auto-restarts Chrome on crash

## Config (top of main.py)



## Output

-  - SQLite database (resume state)
-  - Color-coded Excel report
-  - Waveform archives by year
-  - Full execution log