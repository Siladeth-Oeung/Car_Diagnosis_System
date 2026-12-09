from io import BytesIO

from flask import Blueprint, render_template, send_file
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.auth import login_required
from app.services.maintenance_data import SCHEDULE

bp = Blueprint("maintenance", __name__)


@bp.get("/maintenance")
@login_required
def guide():
    return render_template("maintenance/guide.html", s=SCHEDULE)


@bp.get("/maintenance/export.xlsx")
@login_required
def export_xlsx():
    s = SCHEDULE
    wb = Workbook()
    ws = wb.active
    ws.title = "Maintenance"

    blue = PatternFill("solid", fgColor="0A2A7A")
    grey = PatternFill("solid", fgColor="D9D9D9")
    white_bold = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="999999")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    last_col = 2 + len(s["km"])

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    ws["A1"] = s["title"]
    ws["A1"].font = Font(bold=True, size=14, color="FFFFFF")
    ws["A1"].fill = blue
    ws["A1"].alignment = center
    ws.row_dimensions[1].height = 28

    ws.append(["Kilometer", ""] + s["km"])
    ws.append(["Months", ""] + s["months"])
    for row in (2, 3):
        for c in range(1, last_col + 1):
            cell = ws.cell(row=row, column=c)
            cell.fill = grey
            cell.font = Font(bold=True)
            cell.alignment = center
            cell.border = box
            if row > 1 and c > 2:
                cell.number_format = "#,##0"

    ws.append(["Description", "Capacity"] + ["Replace"] * len(s["km"]))
    for c in range(1, last_col + 1):
        cell = ws.cell(row=4, column=c)
        cell.fill = blue
        cell.font = white_bold
        cell.alignment = center
        cell.border = box

    for item in s["items"]:
        ws.append([item["name"], item["capacity"]] + ["✓" if k in item["at"] else "" for k in s["km"]])
        r = ws.max_row
        for c in range(1, last_col + 1):
            cell = ws.cell(row=r, column=c)
            cell.border = box
            cell.alignment = center if c > 1 else Alignment(vertical="center")

    r = ws.max_row + 1
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=last_col)
    ws.cell(row=r, column=1, value=s["atf_note"]).border = box

    ws.append([s["prices"]["label"], ""] + s["prices"]["values"])
    r = ws.max_row
    for c in range(1, last_col + 1):
        cell = ws.cell(row=r, column=c)
        cell.fill = blue
        cell.font = white_bold
        cell.border = box
        cell.alignment = center if c > 2 else Alignment(wrap_text=True, vertical="center")
        if c > 2:
            cell.number_format = "#,##0"

    ws.append([])
    for n in s["notes"]:
        ws.append(["- " + n])

    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 12
    for i in range(3, last_col + 1):
        ws.column_dimensions[ws.cell(row=2, column=i).column_letter].width = 11
    ws.freeze_panes = "C5"

    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name="ford-ranger-raptor-maintenance.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )