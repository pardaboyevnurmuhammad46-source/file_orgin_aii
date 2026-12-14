import csv
import io
import json

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE


def to_xlsx(columns, rows):
    wb = Workbook()
    ws = wb.active
    ws.append(columns)
    for row in rows:
        ws.append([ILLEGAL_CHARACTERS_RE.sub("", row[c]) for c in columns])
    for line in ws.iter_rows():
        for cell in line:
            cell.data_type = "s"
    for column in ws.columns:
        ws.column_dimensions[column[0].column_letter].width = 22
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_csv(columns, rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: "'" + v if v.startswith(("=", "@", "-")) else v
                         for k, v in row.items()})
    return buf.getvalue().encode("utf-8-sig")


def to_json(columns, rows):
    return json.dumps(rows, ensure_ascii=False, indent=2).encode()


FORMATS = {
    "xlsx": (to_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "csv": (to_csv, "text/csv; charset=utf-8"),
    "json": (to_json, "application/json; charset=utf-8"),
}