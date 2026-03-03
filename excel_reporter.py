import logging
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font
from openpyxl.utils import get_column_letter
from database import get_all_events
import tempfile, shutil, os
log = logging.getLogger(__name__)

HEADERS = ['EventID','EventTime','Magnitude','BN06','BN07','BN08','BS01','BS02','DA','DNA','Status','ArchivePath']

GREEN  = PatternFill('solid', fgColor='C6EFCE')
RED    = PatternFill('solid', fgColor='FFC7CE')
ORANGE = PatternFill('solid', fgColor='FFEB9C')
HEADER_FILL = PatternFill('solid', fgColor='4472C4')
HEADER_FONT = Font(bold=True, color='FFFFFF')

def save_excel(db_path, excel_path):
    events = get_all_events(db_path)
    wb = Workbook()
    ws = wb.active
    ws.title = 'Events'
    ws.append(HEADERS)
    for i, h in enumerate(HEADERS, 1):
        cell = ws.cell(1, i)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    for ev in events:
        row = [
            ev.get('event_id',''),
            ev.get('event_time',''),
            ev.get('magnitude',''),
            'Y' if ev.get('has_bn06') else '',
            'Y' if ev.get('has_bn07') else '',
            'Y' if ev.get('has_bn08') else '',
            'Y' if ev.get('has_bs01') else '',
            'Y' if ev.get('has_bs02') else '',
            'Y' if ev.get('da') else '',
            'Y' if ev.get('dna') else '',
            ev.get('status',''),
            ev.get('archive_path','') or '',
        ]
        ws.append(row)
        status = ev.get('status','')
        rnum = ws.max_row
        fill = GREEN if status=='done' else (RED if status=='dna' else (ORANGE if status=='failed' else None))
        if fill:
            for col in range(1, len(HEADERS)+1):
                ws.cell(rnum, col).fill = fill
    for col in ws.columns:
        ws.column_dimensions[get_column_letter(col[0].column)].width = 18
    tmp = excel_path + '.tmp'
    wb.save(tmp)
    shutil.move(tmp, excel_path)
    log.info('Excel saved: %s (%d events)', excel_path, len(events))