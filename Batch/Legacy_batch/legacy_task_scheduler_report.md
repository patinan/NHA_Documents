# รายงานตรวจสอบ Task Scheduler ระบบเดิม (Legacy) — Server .37 และ .44

**วันที่จัดทำ:** 16 กันยายน 2569  
**แหล่งข้อมูล:** `NHA_Documents/Server/Task App 37 and 44/{Tasks_37, Tasks_44}`  
**จำนวนไฟล์:** 50 ไฟล์ `.job` + `SchedLgU.Txt` (log การรัน) ของแต่ละเครื่อง

---

## 1. สรุปผู้บริหาร

ไฟล์ในโฟลเดอร์นี้เป็น **Windows Task Scheduler 1.0 (`.job` binary format)** ซึ่งถอดรหัสได้สมบูรณ์
จึงสามารถกู้ **เงื่อนไขการตั้งเวลาของงาน batch ระบบเดิมได้ครบทุกงาน** เพื่อใช้เป็นข้อมูลตั้งต้น
ในการตั้งค่า Quartz Scheduler ของระบบใหม่

| หัวข้อ | ผลการตรวจสอบ |
|---|---|
| จำนวนงานทั้งหมด | 50 งาน (เครื่อง .37 = 31, เครื่อง .44 = 19) |
| งานที่เปิดใช้งานอยู่ (Enabled) | 35 งาน (.37 = 23, .44 = 12) |
| งานที่ปิดใช้งาน (Disabled) | 13 งาน (.37 = 6, .44 = 7) |
| ไฟล์เสียหาย อ่านไม่ได้ | 2 ไฟล์ (เครื่อง .37) |
| งานที่เปิดอยู่แต่ทำงานล้มเหลว | 3 งาน |

**บทบาทของแต่ละเครื่อง**

- **เครื่อง .37 = Business Batch** — ตั้ง Due, คิดค่าปรับ, รับรู้รายได้, ประมวลหนี้ค้าง, NPL, ส่งข้อมูลขึ้น SAP
- **เครื่อง .44 = File / CSV Transfer** — อ่าน CSV เข้า DB, ดาวน์โหลดไฟล์จาก SAP, ส่ง NHA002 ให้ธนาคาร, NPL Stat, Damage Due และงาน monitoring ของระบบ
- **งานดูแลระบบ** (AutoCheckMemory, Sync Time, stop-start Instance nha, logman, precompile jsp) ติดตั้งเหมือนกันทั้งสองเครื่อง

---

## 2. ข้อมูลที่ตรวจสอบได้ และที่ตรวจสอบไม่ได้

### ตรวจสอบได้ครบถ้วน

| รายการ | รายละเอียด |
|---|---|
| คำสั่งที่รัน | Path เต็มของไฟล์ `.bat` และ Working Directory |
| เงื่อนไขเวลา | ทุก Trigger (ประเภท, เวลา, วัน/สัปดาห์/เดือน, ช่วงรันซ้ำ) |
| สถานะ | Enabled / Disabled |
| ประวัติ | เวลารันครั้งล่าสุด และ Exit Code ครั้งล่าสุด |
| ตัวเลือกเพิ่มเติม | Flags, ผู้สร้าง (Author), หมายเหตุ (Comment) |
| ประวัติการรันจริง | จาก `SchedLgU.Txt` (.37 ย้อนหลัง 4 วัน, .44 ย้อนหลัง 1 วัน) |

### ตรวจสอบไม่ได้จากโฟลเดอร์นี้

ไฟล์ `.job` ระบุได้เพียงว่าเรียกไฟล์ `.bat` ตัวใด **แต่ไม่ได้บอกว่า `.bat` นั้นเรียก Java Class ใด
ส่งพารามิเตอร์อะไร หรือเชื่อมต่อฐานข้อมูลใด** จึงยังเชื่อมโยง `.bat` เข้ากับ Job ของระบบใหม่ไม่ได้
(ดูสิ่งที่ต้องขอเพิ่มในหัวข้อ 7)

---

## 3. ตารางเงื่อนไขการตั้งเวลา — เครื่อง .37 (Business Batch)

| งาน | เงื่อนไขเวลา | Cron (Quartz) | สถานะ | รันล่าสุด | Exit |
|---|---|---|---|---|---|
| NAR-สร้างลูกหนี้ NAR [รันทุกวันที่ 12 ของทุกเดือน] | MONTHLY_DATE 20:00 day(s) 12 of every month | `0 0 20 12 * ?` | Ready (not running) | 2026-09-12 20:00:00 | 0x0 |
| Sync Time From Server | DAILY 06:00 every 1 day(s) | `0 0 6 * * ?` | Ready (not running) | 2026-09-16 06:00:00 | 0x2 |
| csvFile | DAILY 09:00 every 1 day(s) | `0 0 9 * * ?` | Not scheduled | - | 0x0 |
| logman-start | DAILY 07:00 every 1 day(s) | `0 0 7 * * ?` | Ready (not running) | 2015-09-28 07:00:00 | 0xc0000be9 |
| stop-start Instance nha | WEEKLY 01:00 every 1 week(s) on Sun,Mon,Tue,Wed,Thu,Fri,Sat | `0 0 1 * * ?` | Ready (not running) | 2026-09-16 01:00:00 | 0x0 |
| ข้อมูล Turn around | MONTHLY_DATE 20:00 day(s) 2 of every month | `0 0 20 2 * ?` | Ready (not running) | 2026-09-02 20:00:00 | 0x0 |
| ค่าปรับทังหมด | MONTHLY_DATE 23:30 day(s) 16 of every month | `0 30 23 16 * ?` | Ready (not running) | 2026-08-16 23:30:00 | 0x0 |
| ค่าปรับผ่านธนาคาร | MONTHLY_DATE 20:00 day(s) 15 of every month | `0 0 20 15 * ?` | Ready (not running) | 2026-09-15 20:00:00 | 0x0 |
| ค่าปรับหน้าเคาน์เตอร์ | MONTHLY_DATE 20:00 day(s) 11 of every month<br>MONTHLY_DATE 20:00 day(s) 12 of every month<br>MONTHLY_DATE 20:00 day(s) 13 of every month<br>MONTHLY_DATE 20:00 day(s) 14 of every month<br>MONTHLY_DATE 20:00 day(s) 15 of every month<br>MONTHLY_DATE 10:05 day(s) 16 of every month<br>MONTHLY_DATE 20:00 day(s) 17 of every month<br>MONTHLY_DATE 20:00 day(s) 18 of every month<br>MONTHLY_DATE 20:00 day(s) 19 of every month<br>MONTHLY_DATE 22:00 day(s) 10 of every month | `0 0 20 11 * ?` `0 0 20 12 * ?` `0 0 20 13 * ?` `0 0 20 14 * ?` `0 0 20 15 * ?` `0 0 20 17 * ?` `0 0 20 18 * ?` `0 0 20 19 * ?` `0 0 22 10 * ?` `0 5 10 16 * ?` | Ready (not running) | 2026-09-15 20:00:00 | 0x0 |
| ตรวจสอบหนี้ค้างรันทุกวัน | DAILY 23:00 every 1 day(s) | `0 0 23 * * ?` | Ready (not running) | 2026-09-15 23:00:00 | 0x0 |
| ตั้ง Due ทุกประเภทลูกหนี้ | MONTHLY_DATE 01:00 day(s) 1 of every month | `0 0 1 1 * ?` | Ready (not running) | 2026-09-01 01:00:00 | 0x0 |
| ตั้ง Due ประเภทลูกหนี้จะซื้อจะขาย | MONTHLY_DATE 04:00 day(s) 16 of every month | `0 0 4 16 * ?` | Ready (not running) | 2026-09-16 04:00:00 | 0x0 |
| ตั้ง Due ประเภทลูกหนี้ที่มีการคิดดอกเบี้ย | MONTHLY_DATE 04:00 day(s) 16 of every month | `0 0 4 16 * ?` | Ready (not running) | 2026-09-16 04:00:00 | 0x0 |
| ตั้ง Due ประเภทลูกหนี้ที่ไม่มีการคิดดอกเบี้ย | MONTHLY_DATE 22:00 day(s) 15 of every month | `0 0 22 15 * ?` | Ready (not running) | 2026-09-15 22:00:00 | 0x0 |
| ตั้งดิวน้ำ | MONTHLY_DATE 02:00 day(s) 20 of every month<br>MONTHLY_DATE 04:00 day(s) 1 of every month | `0 0 2 20 * ?` `0 0 4 1 * ?` | Ready (not running) | 2026-09-01 04:00:00 | 0x0 |
| นำค่าปรับขึ้น SAP | MONTHLY_DATE 04:00 day(s) 16 of every month | `0 0 4 16 * ?` | Ready (not running) | 2026-09-16 04:00:00 | 0x0 |
| ประมวลหนี้ค้างชำระตั้งแต่สองงวดหลังคิดค่าปรับ | MONTHLY_DATE 20:00 day(s) 11 of every month<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s)<br>DAILY 20:00 every 1 day(s) | `0 0 20 * * ?` `0 0 20 11 * ?` | Ready (not running) | 2026-09-15 20:00:01 | 0x0 |
| ปรับปรุงลูกหนี้จะซื้อจะขายเป็นเช่าซื้อเอื้ออาทร | DAILY 03:00 every 1 day(s) | `0 0 3 * * ?` | Ready (not running) | 2026-09-16 03:00:00 | 0x0 |
| รับชำระ Bapi034 Clearing LineItem | DAILY 02:00 every 1 day(s) | `0 0 2 * * ?` | Ready (not running) | 2026-09-16 02:00:00 | 0x0 |
| รับชำระ รับรู้รายได้ (เอื้ออาทร, เช่าซื้อ) | DAILY 20:00 every 1 day(s) | `0 0 20 * * ?` | Ready (not running) | 2026-09-15 20:00:01 | 0x0 |
| รับรู้รายได้เทแบงค์และชำระครบเช่าซื้อเอื้ออาทร | DAILY 01:00 every 1 day(s) | `0 0 1 * * ?` | Ready (not running) | 2026-09-16 01:00:00 | 0x0 |
| ล้างเงินล่วงหน้า | MONTHLY_DATE 01:30 day(s) 28 of every month | `0 30 1 28 * ?` | Ready (not running) | 2026-08-28 01:30:00 | 0x1 |
| หยุดรับรู้รายได้ | DAILY 20:00 every 1 day(s) | `0 0 20 * * ?` | Ready (not running) | 2026-09-15 20:00:01 | 0x0 |

### งานที่ปิดใช้งานอยู่ — เครื่อง .37

| งาน | คำสั่ง | เงื่อนไขเวลาเดิม | รันล่าสุด |
|---|---|---|---|
| AutoCheckMemory | `D:\autoprocess\checkmemory\AutoCheckMemory.bat` | ONCE 11:55  \| every 1min for 305min | 2007-12-04 16:59:00 |
| AutoProcessUpdateStatusReCustBook | `D:\autoprocess\AutoProcessUpdateStatusReCustBook.bat` | DAILY 23:59 every 1 day(s) | 2007-01-19 23:59:00 |
| deploy Instance nha | `D:\script\dailyrestart.bat` | ONCE 23:00  | 2010-03-16 23:00:00 |
| logman-stop | `C:\secdgs\PAL\PAL\script\logman-stop.bat` | DAILY 21:00 every 1 day(s) | 2011-12-28 21:00:00 |
| precompile jsp file Instance nha | `D:\OraHome1\bin\precompile-nha.bat` | WEEKLY 04:00 every 1 week(s) on Mon | 2010-02-15 04:00:00 |
| stop & start PerfLog | `C:\perflogs\stop & start PerfLog.bat` | MONTHLY_DATE 00:01 day(s) 1 of every month | 2019-07-01 00:01:00 |

---

## 4. ตารางเงื่อนไขการตั้งเวลา — เครื่อง .44 (File / CSV Transfer)

| งาน | เงื่อนไขเวลา | Cron (Quartz) | สถานะ | รันล่าสุด | Exit |
|---|---|---|---|---|---|
| AutoProcessDamage | DAILY 01:00 every 1 day(s) | `0 0 1 * * ?` | Ready (not running) | 2026-09-16 01:00:00 | 0x0 |
| AutoProcessReadCSVToDB | MONTHLY_DATE 06:00 day(s) 1 of every month | `0 0 6 1 * ?` | Ready (not running) | 2026-09-01 06:00:00 | 0x0 |
| AutoProcessReadCsvToDbWeek | WEEKLY 06:00 every 1 week(s) on Mon | `0 0 6 ? * 2` | Ready (not running) | 2026-09-14 06:00:00 | 0x0 |
| AutoProcessTransferNHA002toBank | MONTHLY_DATE 03:00 day(s) 1 of every month | `0 0 3 1 * ?` | Ready (not running) | 2026-09-01 03:00:00 | 0x0 |
| AutoTransferFile | MONTHLY_DATE 04:00 day(s) 1 of every month | `0 0 4 1 * ?` | Ready (not running) | 2026-09-01 04:00:00 | 0x0 |
| AutoTransferFlieWeek | WEEKLY 04:00 every 1 week(s) on Mon | `0 0 4 ? * 2` | Ready (not running) | 2026-09-14 04:00:00 | 0x0 |
| Delete Apache logs 5 Day  | DAILY 00:10 every 1 day(s) | `0 10 0 * * ?` | Ready (not running) | 2026-09-16 00:10:00 | 0x0 |
| StartAutoNplStat | DAILY 20:30 every 1 day(s) | `0 30 20 * * ?` | Ready (not running) | 2026-09-15 20:30:00 | 0x0 |
| Sync Time From Server | DAILY 06:00 every 1 day(s) | `0 0 6 * * ?` | Ready (not running) | 2026-09-16 06:00:00 | 0x2 |
| netstat-task | DAILY 09:40 every 1 day(s) \| every 1min for 60min | `N/A (repeat every 1min)` | Ready (not running) | 2026-09-15 10:39:00 | 0x0 |
| stop-start Instance nha | WEEKLY 06:30 every 1 week(s) on Sun,Mon,Tue,Wed,Thu,Fri,Sat | `0 30 6 * * ?` | Ready (not running) | 2026-09-16 06:30:00 | 0x0 |
| tns-ping-database-task | DAILY 09:40 every 1 day(s) \| every 1min for 60min | `N/A (repeat every 1min)` | Ready (not running) | 2026-09-15 10:39:00 | 0x0 |

### งานที่ปิดใช้งานอยู่ — เครื่อง .44

| งาน | คำสั่ง | เงื่อนไขเวลาเดิม | รันล่าสุด |
|---|---|---|---|
| AutoCheckMemory | `D:\autoprocess\checkmemory\AutoCheckMemory.bat` | ONCE 11:55  \| every 1min for 305min | 2007-12-04 16:59:00 |
| Mail-Alert_FreeLowDiskSpace | `D:\Check Low Disk Space\Mail-Alert_FreeLowDiskSpace.bat` | DAILY 08:00 every 1 day(s) | 2019-06-02 08:00:00 |
| StartAutoHpSale | `D:\autoprocess\autohpsale\StartAutoHpSale.bat` | DAILY 20:05 every 1 day(s) | 2022-11-02 20:05:00 |
| deploy Instance nha | `D:\script\dailyrestart.bat` | ONCE 23:00  | 2010-10-28 23:00:00 |
| logman-start | `C:\secdgs\PAL\PAL\script\logman-start.bat` | DAILY 07:00 every 1 day(s) | 2022-04-23 07:00:00 |
| ping-database-task | `D:\ping-database-task.bat` | DAILY 09:40 every 1 day(s) \| every 1min for 60min | 2022-04-23 10:39:00 |
| precompile jsp file Instance nha | `D:\OraHome1\bin\precompile-nha.bat` | WEEKLY 04:00 every 1 week(s) on Mon | 2010-02-15 04:00:00 |

---

## 5. ประเด็นที่พบและต้องดำเนินการ

### 5.1 งานที่เปิดใช้งานอยู่ แต่ทำงานล้มเหลว (ความสำคัญสูง)

| งาน | เครื่อง | อาการ | ผลกระทบ |
|---|---|---|---|
| `Sync Time From Server` | **.37 และ .44** | Exit Code = `2` ทุกครั้งที่รัน | เวลาของเครื่อง server อาจไม่ตรงกับ time server — มีผลโดยตรง เพราะ logic ของระบบอิงวันที่ (ตั้ง Due วันที่ 1/15/16, คิดค่าปรับวันที่ 10-19) |
| `logman-start` | .37 | รันสำเร็จครั้งสุดท้าย **28 ก.ย. 2558** จากนั้น log ขึ้น `0x8007052e: Logon failure` **ทุกวัน** | Performance log ของเครื่องไม่ได้ถูกเก็บมา 11 ปี (งาน monitoring ไม่กระทบธุรกิจ) |
| `ล้างเงินล่วงหน้า` | .37 | รอบล่าสุด 28 ส.ค. 2569 Exit Code = `1` | เงินล่วงหน้าของรอบนั้นอาจยังไม่ถูกล้าง — **ต้องตรวจสอบข้อมูลย้อนหลัง** |

> **ข้อควรระวังในการตีความ Exit Code**
> Exit Code ไม่เท่ากับ 0 = ล้มเหลวแน่นอน แต่ Exit Code เท่ากับ 0 **ไม่ได้ยืนยันว่าสำเร็จ**
> เพราะไฟล์ `.bat` คืนค่า 0 แม้โปรแกรม Java ภายในจะทำงานผิดพลาด
> การยืนยันผลจริงต้องดู log ของตัวโปรแกรมเอง ไม่ใช่ log ของ Task Scheduler

### 5.2 ไฟล์เสียหาย อ่านไม่ได้ (ความสำคัญสูง)

| ไฟล์ | สถานะ |
|---|---|
| `หนี้ค้างมากกว่า 2 งวด ลูกหนี้จะซื้อจะขาย[หลังรันค่าปรับวันที่ 10].job` | เนื้อไฟล์เป็น batch script (`consume -disk-space`) ไม่ใช่ไฟล์ `.job` |
| `หนี้ค้างมากกว่า 2 งวด ลูกหนี้เช่าซื้อ[หลังรันค่าปรับวันที่ 15].job` | เนื้อไฟล์เป็น binary รูปแบบอื่น ไม่ใช่ไฟล์ `.job` |

ทั้งสองไฟล์ลงวันที่ 27 ต.ค. 2553 และ `SchedLgU.Txt` แสดงข้อความ
`0x80041313: The task object version is either unsupported or invalid.` **ทุกวัน**
แปลว่าทั้งสองงานนี้ **ไม่เคยทำงานเลยตั้งแต่ปี 2553** ถึงแม้ชื่อไฟล์จะบอกว่าเป็นงานประมวลผลหนี้ค้าง

**ต้องขอ:** ยืนยันกับลูกค้าว่างานสองตัวนี้ถูกยกเลิกไปแล้ว หรือควรมีอยู่ (หากควรมี ต้องขอไฟล์ `.job` ที่ถูกต้อง)

### 5.3 การตั้งค่าที่น่าจะผิดพลาด — `ประมวลหนี้ค้างชำระตั้งแต่สองงวดหลังคิดค่าปรับ`

งานนี้มี 11 Trigger:

- Trigger ที่ 1: `MONTHLY_DATE` วันที่ 11 เวลา 20:00
- Trigger ที่ 2-11: `DAILY` ทุกวัน เวลา 20:00 (ต่างกันแค่วันที่เริ่มมีผล คือ 12-20 และ 25 พ.ย. 2553)

**ผลลัพธ์จริง = รันทุกวัน เวลา 20:00** (ยืนยันจาก `SchedLgU.Txt` ซึ่งพบการรัน 4 ครั้งใน 4 วัน)

แต่รูปแบบที่ผู้สร้างตั้งไว้ (เริ่มมีผลวันที่ 12, 13, 14 ... 20, 25) สื่อว่า **เจตนาเดิมน่าจะต้องการให้รันเฉพาะวันที่ 11-20 และ 25 ของทุกเดือน**
แล้วเลือกประเภท Trigger ผิดเป็น `DAILY` แทน `MONTHLY_DATE`

**ต้องขอ:** ยืนยันกับลูกค้าว่าเจตนาที่ถูกต้องคือแบบใด **ก่อน** ย้ายไประบบใหม่
หากยึดตามพฤติกรรมปัจจุบันจะได้ `0 0 20 * * ?` (ทุกวัน) หากยึดตามเจตนาจะได้ `0 0 20 11-20,25 * ?`

### 5.4 ประเด็นอื่นที่ต้องยืนยันกับลูกค้า

| งาน | เครื่อง | ประเด็น |
|---|---|---|
| `StartAutoHpSale` | .44 | ถูกปิดใช้งานตั้งแต่ 2 พ.ย. 2565 (เดิมรันทุกวัน 20:05) — ปิดโดยตั้งใจ หรือลืมเปิดกลับ |
| `csvFile` | .37 | ไม่มีคำสั่ง (`command` ว่าง) สถานะ "Not scheduled" ไม่เคยรัน — เป็นงานร่างที่ยังไม่เสร็จ |
| `AutoProcessUpdateStatusReCustBook` | .37 | ปิดใช้งาน รันครั้งสุดท้าย 19 ม.ค. 2550 |
| `stop-start Instance nha` | .37 vs .44 | ตั้งเวลาต่างกัน (.37 = 01:00, .44 = 06:30) น่าจะจงใจเหลื่อมเวลา — ขอยืนยัน |
| `AutoTransferFile` / `AutoTransferFlieWeek` | .44 | เรียกไฟล์ `.bat` ตัวเดียวกัน (`Download_SAP_7th.bat`) ทั้งรายเดือนและรายสัปดาห์ — ขอยืนยันว่าถูกต้อง |

---

## 6. หมายเหตุทางเทคนิคสำหรับทีมพัฒนา

1. **งานที่มีหลาย Trigger แปลงเป็น Cron เดียวไม่ได้** ต้องสร้างหลาย Trigger ในระบบใหม่
   - `ค่าปรับหน้าเคาน์เตอร์` = 10 Trigger (สังเกตว่าวันที่ 16 เวลา **10:05** และวันที่ 10 เวลา **22:00** ต่างจากวันอื่นที่ 20:00)
   - `ตั้งดิวน้ำ` = 2 Trigger (วันที่ 20 เวลา 02:00 และวันที่ 1 เวลา 04:00)
2. **งาน monitoring ที่รันซ้ำทุก 1 นาที** (`netstat-task`, `tns-ping-database-task`) ไม่มี Cron ที่เทียบเท่าตรง ๆ และเป็นงานระดับ infrastructure ไม่ใช่ business batch จึงไม่อยู่ในขอบเขตการย้ายระบบ
3. **`stop-start Instance nha`** ตั้งเป็น WEEKLY ครบทั้ง 7 วัน ซึ่งมีผลเท่ากับรันทุกวัน
4. **Log ของสองเครื่องใช้รูปแบบวันที่ต่างกัน** — .37 เป็น ค.ศ. รูปแบบอเมริกัน (`9/15/2026`) ส่วน .44 เป็น พ.ศ. รูปแบบไทย (`15/9/2569`) แสดงว่า Locale ของ OS ตั้งไว้ไม่เหมือนกัน ควรตรวจสอบว่ามีผลต่อการทำงานของโปรแกรมหรือไม่
5. **ช่วงเวลาของ Log ที่มีอยู่สั้นมาก** (.37 = 4 วัน, .44 = 1 วัน) ใช้ยืนยันความถี่การรันได้ แต่ใช้ประเมินอัตราความล้มเหลวระยะยาวไม่ได้
6. ระบบใหม่ (nha-backend) มี Quartz Job รองรับแล้วบางส่วน เช่น `InAutoDueJob`, `InAutoFineJob`, `InAutoIncomeJob`, `InAutoWaterJob`, `DmAutoProcessCheckDebtAllJob`, `CtAutoStopDueDiJob` โดย Cron Expression เก็บอยู่ในฐานข้อมูล (ตาราง `QRTZ_*`) ไม่ได้อยู่ในซอร์สโค้ด

---

## 7. สิ่งที่ต้องขอจากลูกค้าเพิ่มเติม

เพื่อเชื่อมโยง `.bat` แต่ละตัวเข้ากับโปรแกรม Java เดิม และย้ายมาเป็น Quartz Job ของระบบใหม่
ขอไฟล์ `.bat` ทั้งหมด พร้อมไฟล์ `.log` ที่อยู่ในโฟลเดอร์เดียวกัน จาก path ต่อไปนี้ (ได้จากการถอดไฟล์ `.job` แล้ว)

**เครื่อง .37**

```
D:\autoprocess\due\type0\   D:\autoprocess\due\type1\
D:\autoprocess\due\type2\   D:\autoprocess\due\type3\
D:\autoprocess\auto_in\fine\        D:\autoprocess\auto_in\fineBank\
D:\autoprocess\auto_in\fineAll\     D:\autoprocess\auto_in\water\
D:\autoprocess\auto_in\turnAround\  D:\autoprocess\auto_in\stopduedi\
D:\autoprocess\AutoProcessDM\dm\    D:\autoprocess\AutoProcessDM\check_debt\
D:\autoprocess\discount\            D:\autoprocess\pm\
D:\autoprocess\reenablereceipt\     D:\autoprocess\clearacceptincome\
D:\autoprocess\autonpl\             D:\autoprocess\convertBuyingToHirePurchase\
D:\autoprocess\autoBapi034ClearingLineItem\
```

**เครื่อง .44**

```
D:\autoprocess\damageDue\
D:\autoprocess\AutoProcessReadCSVToDB\
D:\autoprocess\autonplstat\
D:\autoprocess\autohpsale\
```

---

## 8. ไฟล์ผลลัพธ์

| ไฟล์ | คำอธิบาย |
|---|---|
| `Spec/server/legacy_task_schedule.xlsx` | ข้อมูลดิบทั้งหมด 4 ชีต (ดูรายละเอียดด้านล่าง) |
| `Spec/server/legacy_task_scheduler_report.html` | รายงานฉบับนี้ (สำหรับส่งลูกค้า) |
| `Spec/server/legacy_task_scheduler_report.md` | ต้นฉบับรายงานฉบับนี้ |
| `Spec/server/parse_win_job.py` | โปรแกรมถอดไฟล์ `.job` ใช้ซ้ำได้หากลูกค้าส่งข้อมูลชุดใหม่ |
| `Spec/server/build_task_schedule_xlsx.py` | โปรแกรมสร้างไฟล์ Excel จากโฟลเดอร์ `.job` (สร้างใหม่ได้ตลอด) |

### ชีตในไฟล์ `legacy_task_schedule.xlsx`

| ชีต | จำนวนแถว | เนื้อหา |
|---|---|---|
| `Summary` | 50 | 1 แถว = 1 งาน รวมสถานะ คำสั่ง เงื่อนไขเวลาทุก Trigger Cron รันล่าสุด Exit Code และหมายเหตุ |
| `Triggers` | 68 | 1 แถว = 1 Trigger (ข้อมูลดิบสำหรับตั้งค่า Quartz) |
| `Findings` | 12 | ประเด็นที่พบ แยกตามระดับความสำคัญ พร้อมสิ่งที่ต้องดำเนินการ |
| `Request Files` | 26 | Path ที่ต้องขอไฟล์ `.bat` เพิ่มจากลูกค้า พร้อมงานที่เกี่ยวข้อง |

**การใช้สี:** แถวสีแดง = ไฟล์เสียหาย / ประเด็นระดับสูง, แถวสีเหลือง = งานที่เปิดอยู่แต่ Exit Code ไม่เป็น 0 / ประเด็นระดับกลาง, แถวสีเทา = งานที่ปิดใช้งาน

**วิธีสร้างไฟล์ Excel ใหม่**

```
python3 Spec/server/build_task_schedule_xlsx.py "<โฟลเดอร์ที่มี Tasks_37 และ Tasks_44>"
```
