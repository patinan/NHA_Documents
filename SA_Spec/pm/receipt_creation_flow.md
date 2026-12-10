# Flow การสร้างใบเสร็จ (ใบเสร็จรับเงิน) — Module PM

สรุปการทำงานจาก reference project (`SourceCode/DmEX/workspace`)

## 1. ภาพรวม

ใบเสร็จเก็บในตาราง `PM_BILL` ("ใบเสร็จรับชำระ") แยกประเภทตามคอลัมน์ `BILL_TYPE`:

| BILL_TYPE | ความหมาย |
|:---:|---|
| 1 | ใบเสร็จหน้างาน |
| 2 | ใบเสร็จเขียน |
| 3 | ใบเสร็จชำระผ่านธนาคาร |
| 4 | ใบเสร็จของระบบเก่า |
| 5 | คืนเงินบัตรเอื้ออาทร |
| 6 | รับชำระล่วงหน้า |
| 9 | Off-line |

สถานะใบเสร็จ (`PM_BILL.STATUS`): 1-ใช้งาน, 20-ยกเลิกไม่ได้ใช้งาน, 21-ยกเลิกในวันเดียวกัน, 23-ยกเลิกข้ามวันปกติ, 24-ยกเลิกข้ามวันกรณีพิเศษ, 31-คืนเงินบน FE, 32-คืนเงินบน SAP, 4-โอนเงิน, 5-ทวงถามใบเสร็จ

### จอที่เกี่ยวข้อง

| จอ | หน้าที่ |
|---|---|
| PM0I020 | เบิก/คืนเล่มใบเสร็จ และจองช่วงเลขให้ counter |
| PM2I060NEW | รับชำระ**ลูกหนี้**หน้างาน (จอแคชเชียร์หลัก) |
| PM2I010 | ออกใบเสร็จสำหรับ**เจ้าหนี้/GL** แทน สช. |
| PM2I070 / PM2I011 | ใบเสร็จเขียน / กรณีอื่น (ใช้ตาราง `*_BATCH`) |

## 2. การเตรียมเลขใบเสร็จ (ก่อนออกใบเสร็จได้)

1. **เบิกเล่มใบเสร็จ** (จอ PM0I020) — บันทึกลง `PM_BILL_TRAN` ("ตารางเบิกจ่ายใบเสร็จ")
   - `DR_CR = 'CR'` = เบิก, `DR_CR = 'DR'` = คืน
2. **จองช่วงเลขให้ช่องรับชำระ** — บันทึกลง `PM_FEBILL` ("จองช่วงใบเสร็จสำหรับ counter รับเงิน")
   - key: `BP_CODE` (หน่วยงานรับชำระ) + `CASHIER_ID` (ช่องรับชำระ) + ช่วงเลข `NO_START` – `NO_END`

## 3. Flow การออกใบเสร็จ (PM2I060NEW / PM2I010 pattern เดียวกัน)

### Step 1: ค้นหาผู้ชำระ + รายการหนี้ (ดึงจาก SAP)

- **ลูกหนี้** (PM2I060NEW): ค้นหาด้วย `BAPI_ZAR_I_027` → เก็บ temp ที่ `PM_AR_TEMP` → เลือกรายแล้วดึง open items ด้วย `BAPI_ZAR_I_011` มาแสดงเป็นรายการที่ต้องชำระ (`PM2I060NEWAction.queryAr` / `fwQuery`)
- **เจ้าหนี้** (PM2I010): ค้น vendor จาก SAP ด้วย `BAPI_ZAP_I_002` (ตาราง LFA1) → เก็บ temp ที่ `PM_AP_TEMP`
- **รายการ GL / รายการอื่น ๆ**: ดึง config จาก `PM_MAPPING` (mapping id → รหัสบัญชี เช่น `H0261` เงินสด, `D0071` เช็ค)

### Step 2: เลือกรายการ + กำหนดเลขที่ใบเสร็จ

- เลือกรายการที่จะชำระ (รวมถึง ส่วนลด / บัญชีพัก / รับชำระล่วงหน้า / ลด-ยกเว้นค่าปรับ)
- กดปุ่ม **"กำหนดเลขที่ใบเสร็จ"** → อ่าน `NO_START` จาก `PM_FEBILL` ของ counter นั้นมาใส่เป็น `billNo`

### Step 3: เลือกวิธีชำระ (= กด Save)

เงินสด / เช็ค / Pay-in / แคชเชียร์เช็ค / ดราฟท์ / บัตรเดบิต / บัตรเครดิต / QR Code (`PM2I010Action.java:106`)

### Step 4: Validation ก่อนบันทึก

| ตรวจสอบ | วิธี |
|---|---|
| เลขใบเสร็จซ้ำหรือไม่ | `pmCheckBillNo` — select จาก `PM_BILL` |
| เลขอยู่ในช่วงที่เบิกแล้วหรือไม่ | `pmCheckBillDrCr` — เช็ค `PM_BILL_TRAN` รายการล่าสุดที่ `DR_CR='CR'` ครอบเลขนั้น (ถ้าไม่เจอ = "ยังไม่มีการเบิกใบเสร็จ") |
| เลขถัดไปเกินช่วงที่จองหรือไม่ | คำนวณ billNo + 1 ถ้าชน `NO_END` → บังคับระบุเลขใหม่ |
| ยอดเงิน | ยอดรับชำระต้องตรงกับยอดเงินสด/เช็คที่ระบุ |

### Step 5: บันทึกลง DB (transaction เดียว)

ผ่าน session EJB `PMCtrlBean.PM2I010Save` (CMP entity beans):

| ตาราง | เก็บอะไร |
|---|---|
| `PM_BILL` | header ใบเสร็จ (BILL_NO, BILL_DATE, BP_CODE, CASHIER_ID, ยอดรวม, STATUS=1) |
| `PM_BILL_ITEM` | รายการรับชำระแต่ละบรรทัด |
| `PM_BILL_PAY` | วิธีชำระ (CH/CK/PI/CC/DF/DR/CR/QR + ข้อมูลเช็ค/ธนาคาร) |
| `PM_BILL_POST` | header สำหรับส่ง SAP (BAPI_ZAR_I_005) |
| `PM_BILL_ACTION` | บรรทัด action ฝั่ง SAP (เดบิตเงินสด H0261 ฯลฯ) |
| `PM_BILL_DOC` | เอกสารเคลียร์ open item (FIDOC/FISCYEAR/ITEM, flag F=เต็มจำนวน, P=บางส่วน) |

### Step 6: เลื่อนเลขใบเสร็จ

`update PM_FEBILL set NO_START = <เลขถัดไป>` ของ BP_CODE + CASHIER_ID นั้น (`PM2I010Action.java:876`)

### Step 7: ส่งเข้า SAP (realtime)

1. เรียก `BAPI_ZAR_I_005` (post การรับชำระ: header + action + doc)
2. ได้ `FIDOC` + `FIYEAR` กลับมา → `update PM_BILL set FIDOC, FIYEAR`
3. กรณีกลับมารับรู้รายได้ ใช้ `BAPI_ZAR_I_024`
4. **ถ้า SAP fail**: insert `PM_BILL_LOG` — ใบเสร็จยังถือว่าออกแล้ว (มีผลใน DB) แล้วไล่ post ซ้ำภายหลังเป็น batch (`PM_BATCH_GRP` = บันทึกการ posting ของใบเสร็จ)

### Step 8: พิมพ์ใบเสร็จ

เก็บ `printBillBean` / `printBillList` ใน session → gen Excel ผ่าน `nha/report/excel/ReportBillPM2I010.java` / `ReportBillPMBeforeINetClear.java` → สั่งพิมพ์

## 4. ไฟล์อ้างอิงหลัก

| ไฟล์ | เนื้อหา |
|---|---|
| `nhaWEB/src/nha/pm/action/PM2I010Action.java` | Save ครบทุก step (~1,200 บรรทัด อ่านง่ายสุด) |
| `nhaWEB/src/nha/pm/action/PM2I060NEWAction.java` | จอรับชำระลูกหนี้ (~3,800 บรรทัด) |
| `nhaEJB/ejbModule/nha/pm/session/PMCtrlBean.java:289` | `PM2I010Save` — บันทึกทุกตารางใน tx เดียว |
| `nhaWEB/src/nha/pm/action/query/utils/PMQueryUtils.java` | `pmCheckBillNo:1000`, `pmCheckBillDrCr:1090` |

> หมายเหตุ: ไฟล์ reference บางไฟล์มี NUL bytes — grep ตรง ๆ ไม่เจอ ต้องใช้ `grep -a` หรือ `tr -d '\000'` ก่อน
