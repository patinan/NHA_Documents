#!/usr/bin/env python3
"""
สร้าง legacy_task_schedule.xlsx จากโฟลเดอร์ไฟล์ .job ของ Windows Task Scheduler 1.0

Usage:
    python3 build_task_schedule_xlsx.py "<dir ที่มี Tasks_37 / Tasks_44>" [output.xlsx]

ตัวอย่าง:
    python3 build_task_schedule_xlsx.py "/mnt/c/Workspace/WorkspaceNHA/NHA_Documents/Server/Task App 37 and 44"

ต้องมี openpyxl (pip install openpyxl)
อ่านรูปแบบไฟล์ .job ด้วย parse_win_job.py ที่อยู่โฟลเดอร์เดียวกัน
"""
import sys, os, glob, struct, collections

BASE = os.path.dirname(os.path.abspath(__file__))
SRC  = sys.argv[1] if len(sys.argv) > 1 else "/mnt/c/Workspace/WorkspaceNHA/NHA_Documents/Server/Task App 37 and 44"
OUT  = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "legacy_task_schedule.xlsx")

# โหลดฟังก์ชัน parse() จาก parse_win_job.py (ตัดส่วน main ออก)
_src = open(os.path.join(BASE, "parse_win_job.py"), encoding="utf-8").read().split("out=[]")[0]
_ns = {}
exec(_src, _ns)
parse = _ns["parse"]

DOW = {"Sun": 1, "Mon": 2, "Tue": 3, "Wed": 4, "Thu": 5, "Fri": 6, "Sat": 7}


def cron(t):
    hh, mm = (int(x) for x in t["start_time"].split(":"))
    ty, rec = t["type"], t.get("recur", "")
    if t["repeat_every_min"]:
        return "N/A (repeat every %smin)" % t["repeat_every_min"]
    if ty == "DAILY":
        return f"0 {mm} {hh} * * ?"
    if ty == "WEEKLY":
        days = rec.split(" on ")[-1].split(",") if " on " in rec else []
        if len(days) == 7:
            return f"0 {mm} {hh} * * ?"
        return "0 %d %d ? * %s" % (mm, hh, ",".join(str(DOW[d]) for d in days))
    if ty == "MONTHLY_DATE":
        d = rec.split("day(s) ")[1].split(" of ")[0]
        return f"0 {mm} {hh} {d} * ?"
    return "N/A (%s)" % ty


# อ่านทุกไฟล์ .job -> rows (1 row = 1 trigger)
rows = []
for d, sv in [("Tasks_37", ".37"), ("Tasks_44", ".44")]:
    for p in sorted(glob.glob(os.path.join(SRC, d, "*.job"))):
        name = os.path.basename(p)[:-4]
        b = open(p, "rb").read()
        if len(b) < 0x44 or struct.unpack_from("<H", b, 0x14)[0] != 0x46:
            rows.append(dict(server=sv, task=name, status="CORRUPT / not a .job file",
                             enabled="", command="", working_dir="", last_run="", last_exit="",
                             trigger_no="", trigger_type="", time="", recurrence="",
                             repeat="", cron_equivalent=""))
            continue
        r = parse(p)
        en = "NO" if ("DISABLED" in r["flag_names"] or r["status"] == "Disabled") else "YES"
        base = dict(server=sv, task=name, status=r["status"], enabled=en,
                    command=r["command"], working_dir=r["working_dir"],
                    last_run=r["last_run"] or "", last_exit=r["exitcode"])
        if not r["triggers"]:
            rows.append(dict(base, trigger_no="0", trigger_type="(none)", time="",
                             recurrence="", repeat="", cron_equivalent=""))
            continue
        for i, t in enumerate(r["triggers"], 1):
            rep = (f"every {t['repeat_every_min']}min for {t['repeat_duration_min']}min"
                   if t["repeat_every_min"] else "")
            rows.append(dict(base, trigger_no=str(i), trigger_type=t["type"], time=t["start_time"],
                             recurrence=t.get("recur", ""), repeat=rep, cron_equivalent=cron(t)))

# ---------------------------------------------------------------- Excel
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = Workbook()

HDR  = PatternFill("solid", fgColor="0D47A1")
HF   = Font(name="Sarabun", bold=True, color="FFFFFF", size=11)
BF   = Font(name="Sarabun", size=10)
MONO = Font(name="Consolas", size=10)
BAD  = PatternFill("solid", fgColor="FFCDD2")
WARN = PatternFill("solid", fgColor="FFF9C4")
OFF  = PatternFill("solid", fgColor="EEEEEE")
THIN = Border(*[Side(style="thin", color="BDBDBD")] * 4)
TOP  = Alignment(vertical="top", wrap_text=True)


def style(ws, widths, nrows, ncols):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in range(1, ncols + 1):
        cell = ws.cell(1, c)
        cell.fill = HDR
        cell.font = HF
        cell.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}{nrows}"
    for r in range(2, nrows + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(r, c)
            cell.border = THIN
            cell.alignment = TOP
            if not cell.font.name:
                cell.font = BF


# ---------- Sheet 1: Summary (1 แถว = 1 งาน) ----------
g = collections.OrderedDict()
for r in rows:
    g.setdefault((r["server"], r["task"]), []).append(r)

ws = wb.active
ws.title = "Summary"
ws.append(["Server", "ชื่องาน (Task)", "สถานะ", "ใช้งาน", "คำสั่ง (.bat)", "Working Directory",
           "จำนวน Trigger", "เงื่อนไขเวลา", "Cron (Quartz)", "รันล่าสุด", "Exit Code", "หมายเหตุ"])

NOTE = {
    (".37", "Sync Time From Server"): "ล้มเหลวทุกรอบ (exit 2) - เวลาเครื่องอาจไม่ sync",
    (".44", "Sync Time From Server"): "ล้มเหลวทุกรอบ (exit 2) - เวลาเครื่องอาจไม่ sync",
    (".37", "logman-start"): "เปิดอยู่แต่ล้มเหลวทุกวันตั้งแต่ 2558 (logon failure 0x8007052e)",
    (".37", "ล้างเงินล่วงหน้า"): "รอบล่าสุด exit 1 - ต้องตรวจสอบข้อมูลย้อนหลัง",
    (".37", "ประมวลหนี้ค้างชำระตั้งแต่สองงวดหลังคิดค่าปรับ"):
        "11 trigger: 1 MONTHLY + 10 DAILY -> ผลจริงรันทุกวัน สงสัยตั้งค่าผิด เจตนาน่าจะเป็นวันที่ 11-20,25",
    (".37", "csvFile"): "ไม่มีคำสั่ง ไม่เคยรัน - งานร่าง",
    (".44", "StartAutoHpSale"): "ปิดใช้งานตั้งแต่ 2 พ.ย. 2565 - ขอยืนยันว่าตั้งใจปิด",
    (".44", "AutoTransferFile"): "ใช้ .bat ตัวเดียวกับ AutoTransferFlieWeek",
    (".44", "AutoTransferFlieWeek"): "ใช้ .bat ตัวเดียวกับ AutoTransferFile",
    (".44", "deploy Instance nha"): "status=Disabled แต่ไม่มี DISABLED flag (งานตายแล้วจากปี 2553)",
    (".37", "ค่าปรับหน้าเคาน์เตอร์"): "10 trigger - วันที่ 16 เวลา 10:05 และวันที่ 10 เวลา 22:00 ต่างจากวันอื่น",
    (".37", "ตั้งดิวน้ำ"): "2 trigger - วันที่ 20 @02:00 และวันที่ 1 @04:00",
    (".37", "stop-start Instance nha"): "WEEKLY ครบ 7 วัน = รันทุกวัน (.44 ตั้ง 06:30 เหลื่อมกัน)",
    (".44", "stop-start Instance nha"): "WEEKLY ครบ 7 วัน = รันทุกวัน (.37 ตั้ง 01:00 เหลื่อมกัน)",
    (".44", "netstat-task"): "monitoring รันซ้ำทุก 1 นาที - ไม่มี cron เทียบเท่า / นอกขอบเขต migrate",
    (".44", "tns-ping-database-task"): "monitoring รันซ้ำทุก 1 นาที - ไม่มี cron เทียบเท่า / นอกขอบเขต migrate",
}
CORRUPT = "เนื้อไฟล์ไม่ใช่ .job - log ขึ้น 0x80041313 ทุกวัน ไม่เคยทำงานตั้งแต่ 2553 ต้องขอไฟล์ที่ถูกต้อง"

for (sv, t), rs in g.items():
    r0 = rs[0]
    if r0["status"].startswith("CORRUPT"):
        ws.append([sv, t, "ไฟล์เสียหาย", "-", "-", "-", 0, "-", "-", "-", "-", CORRUPT])
        continue
    trig = [x for x in rs if x["trigger_type"]]
    ws.append([
        sv, t, r0["status"], "ใช้งาน" if r0["enabled"] == "YES" else "ปิด",
        r0["command"] or "(ว่าง)", r0["working_dir"] or "-", len(trig),
        "\n".join(f"{x['trigger_type']} {x['time']} {x['recurrence']}"
                  + (f" | ซ้ำ {x['repeat']}" if x["repeat"] else "") for x in trig),
        "\n".join(sorted(set(x["cron_equivalent"] for x in trig))),
        r0["last_run"] or "-", r0["last_exit"], NOTE.get((sv, t), ""),
    ])

n = ws.max_row
style(ws, [8, 40, 20, 9, 46, 34, 10, 46, 26, 20, 11, 52], n, 12)
for r in range(2, n + 1):
    ws.cell(r, 9).font = MONO
    ws.cell(r, 5).font = MONO
    st, en, ex = ws.cell(r, 3).value, ws.cell(r, 4).value, ws.cell(r, 11).value
    fill = None
    if st == "ไฟล์เสียหาย":
        fill = BAD
    elif en == "ใช้งาน" and ex not in ("0x0", "-"):
        fill = WARN
    elif en == "ปิด":
        fill = OFF
    if fill:
        for c in range(1, 13):
            ws.cell(r, c).fill = fill

# ---------- Sheet 2: Triggers (1 แถว = 1 trigger) ----------
ws2 = wb.create_sheet("Triggers")
ws2.append(["Server", "ชื่องาน (Task)", "Trigger #", "ประเภท", "เวลา", "เงื่อนไขการเกิดซ้ำ",
            "รันซ้ำระหว่างวัน", "Cron (Quartz)", "คำสั่ง (.bat)", "ใช้งาน"])
for r in rows:
    if not r["trigger_type"]:
        continue
    ws2.append([r["server"], r["task"], int(r["trigger_no"]), r["trigger_type"], r["time"],
                r["recurrence"], r["repeat"] or "-", r["cron_equivalent"], r["command"],
                "ใช้งาน" if r["enabled"] == "YES" else "ปิด"])
n2 = ws2.max_row
style(ws2, [8, 40, 9, 16, 8, 30, 26, 26, 46, 9], n2, 10)
for r in range(2, n2 + 1):
    ws2.cell(r, 8).font = MONO
    ws2.cell(r, 9).font = MONO
    if ws2.cell(r, 10).value == "ปิด":
        for c in range(1, 11):
            ws2.cell(r, c).fill = OFF

# ---------- Sheet 3: Findings ----------
ws3 = wb.create_sheet("Findings")
ws3.append(["ลำดับ", "ระดับ", "หัวข้อ", "เครื่อง", "รายละเอียด", "สิ่งที่ต้องทำ"])
F = [
    ("สูง", "งานเปิดอยู่แต่ล้มเหลว: Sync Time From Server", ".37 และ .44",
     "Exit Code = 2 ทุกครั้งที่รัน เวลาของเครื่องอาจไม่ตรงกับ time server",
     "ตรวจสอบ time sync - สำคัญเพราะ logic ระบบอิงวันที่ (ตั้ง Due 1/15/16, ค่าปรับ 10-19)"),
    ("สูง", "ไฟล์เสียหาย 2 ไฟล์ (หนี้ค้างมากกว่า 2 งวด จะซื้อจะขาย / เช่าซื้อ)", ".37",
     "เนื้อไฟล์ไม่ใช่ .job log ขึ้น 0x80041313 ทุกวัน ไม่เคยทำงานเลยตั้งแต่ ต.ค. 2553",
     "ยืนยันกับลูกค้าว่างานถูกยกเลิกแล้วหรือไม่ หากยังต้องมี ขอไฟล์ .job ที่ถูกต้อง"),
    ("สูง", "ตั้งค่าน่าจะผิด: ประมวลหนี้ค้างชำระตั้งแต่สองงวดหลังคิดค่าปรับ", ".37",
     "11 trigger = MONTHLY วันที่ 11 + DAILY อีก 10 ตัว ผลจริงคือรันทุกวัน 20:00 "
     "แต่ begin date (12-20,25) สื่อว่าเจตนาคือวันที่ 11-20 และ 25",
     'ยืนยันเจตนากับลูกค้าก่อน migrate: ทุกวัน "0 0 20 * * ?" หรือ "0 0 20 11-20,25 * ?"'),
    ("กลาง", "งานเปิดอยู่แต่ล้มเหลว: ล้างเงินล่วงหน้า", ".37",
     "รอบล่าสุด 28 ส.ค. 2569 Exit Code = 1",
     "ตรวจสอบว่าเงินล่วงหน้ารอบนั้นถูกล้างครบหรือไม่"),
    ("กลาง", "งานเปิดอยู่แต่ล้มเหลว: logman-start", ".37",
     "สำเร็จครั้งสุดท้าย 28 ก.ย. 2558 จากนั้นขึ้น 0x8007052e logon failure ทุกวัน",
     "งาน monitoring ไม่กระทบธุรกิจ - แจ้งลูกค้าเพื่อปิดหรือแก้ credential"),
    ("กลาง", "StartAutoHpSale ถูกปิดใช้งาน", ".44",
     "ปิดตั้งแต่ 2 พ.ย. 2565 เดิมรันทุกวัน 20:05",
     "ยืนยันว่าปิดโดยตั้งใจ หรือลืมเปิดกลับ"),
    ("ต่ำ", "csvFile เป็นงานร่าง", ".37",
     "ไม่มีคำสั่ง (command ว่าง) สถานะ Not scheduled ไม่เคยรัน",
     "ยืนยันว่าลบทิ้งได้"),
    ("ต่ำ", "AutoTransferFile และ AutoTransferFlieWeek ใช้ .bat เดียวกัน", ".44",
     "ทั้งคู่เรียก Download_SAP_7th.bat ตัวเดียวกัน (รายเดือน วันที่ 1 @04:00 และรายสัปดาห์ จันทร์ @04:00)",
     "ยืนยันว่าถูกต้องตามที่ต้องการ"),
    ("ต่ำ", "stop-start Instance nha ตั้งเวลาเหลื่อมกัน", ".37 / .44",
     ".37 = 01:00, .44 = 06:30 (WEEKLY ครบ 7 วัน = รันทุกวัน)",
     "ยืนยันว่าเหลื่อมเวลาโดยตั้งใจ"),
    ("ต่ำ", "Locale ของสองเครื่องต่างกัน", ".37 / .44",
     "log .37 เป็น ค.ศ. แบบอเมริกัน (9/15/2026) ส่วน .44 เป็น พ.ศ. แบบไทย (15/9/2569)",
     "ตรวจสอบว่ามีผลต่อการ parse วันที่ในโปรแกรมหรือไม่"),
    ("ข้อมูล", "ข้อจำกัดของข้อมูลชุดนี้", "-",
     "ไฟล์ .job บอกได้แค่ .bat ที่เรียก ไม่บอก Java class / parameter / DB target "
     "และ log มีย้อนหลังสั้นมาก (.37 = 4 วัน, .44 = 1 วัน)",
     "ขอไฟล์ .bat + .log ทั้งหมดจาก D:\\autoprocess\\** (ดูชีต Request Files)"),
    ("ข้อมูล", "การตีความ Exit Code", "-",
     "Exit != 0 คือล้มเหลวแน่นอน แต่ Exit = 0 ไม่ยืนยันว่าสำเร็จ เพราะ .bat คืน 0 แม้ Java ข้างในพัง",
     "ยืนยันผลจริงต้องดู log ของตัวโปรแกรม ไม่ใช่ log ของ Task Scheduler"),
]
for i, f in enumerate(F, 1):
    ws3.append([i] + list(f))
n3 = ws3.max_row
style(ws3, [7, 10, 46, 14, 66, 60], n3, 6)
LV = {"สูง": BAD, "กลาง": WARN}
for r in range(2, n3 + 1):
    lv = ws3.cell(r, 2).value
    if lv in LV:
        for c in range(1, 7):
            ws3.cell(r, c).fill = LV[lv]

# ---------- Sheet 4: Request Files ----------
ws4 = wb.create_sheet("Request Files")
ws4.append(["Server", "Path ที่ต้องขอ", "งานที่เกี่ยวข้อง"])
seen = collections.OrderedDict()
for r in rows:
    wd = r["working_dir"]
    if not wd or not wd.lower().startswith("d:\\autoprocess"):
        continue
    seen.setdefault((r["server"], wd), set()).add(r["task"])
for (sv, wd), ts in seen.items():
    ws4.append([sv, wd, "\n".join(sorted(ts))])
n4 = ws4.max_row
style(ws4, [8, 50, 52], n4, 3)
for r in range(2, n4 + 1):
    ws4.cell(r, 2).font = MONO

wb.save(OUT)
print(f"saved {OUT}")
print(f"  Summary       : {ws.max_row - 1} tasks")
print(f"  Triggers      : {ws2.max_row - 1} triggers")
print(f"  Findings      : {ws3.max_row - 1} findings")
print(f"  Request Files : {ws4.max_row - 1} paths")
