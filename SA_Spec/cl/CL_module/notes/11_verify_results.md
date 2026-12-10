# CL Module SA — Step 11: live-DB verify pack, RESULTS

Run date **2026-08-22** on the live NHAFE schema (`nha-dbq.sh`, read-only, `192.168.166.131:1521/fedb10pdb`).
Every query below was executed; the numbers are copied from the runner output, not estimated.
These results are the source of §4.1 of `CL_module_SA_user.html`.

## V1 — CL_AUTO_PROCESS_LOG per PROCESS_NAME (OQ-F1, OQ-F4)

```
PROCESS_NAME                    TYPE  RUNS    FIRST_RUN            LAST_RUN
AutoDue                         A     16212   2007-09-28 10:31:34  2026-02-25 03:00:01
CT3P020                         A      5576   2009-08-11 02:05:47  2026-02-25 01:00:09
AutoProcessCheckDebtAll         A     61116   2008-02-20 17:31:49  2026-02-24 23:39:57
autoFine                        A      4944   2007-10-11 09:56:04  2026-02-16 23:30:05
AutoUpFine                      A       354   2007-11-02 19:19:06  2026-02-16 04:24:16
AutoUpDiscount                  A       321   2007-10-30 04:02:10  2026-02-16 04:01:35
stopdi                          A       671   2007-10-22 20:37:38  2026-02-01 21:02:58
autoDM                          A      1055   2010-11-11 20:01:34  2024-08-13 20:13:04
AutoIncome                      A      5615   2007-10-15 21:25:23  2024-06-29 01:13:23
autoWater                       A      1638   2007-10-03 07:03:58  2019-01-01 04:00:35
estimationSP                    M    190734   2009-12-22 17:51:42  2012-11-27 11:27:40
estimation                      M        51   2009-12-22 16:08:25  2012-11-27 09:24:32
AutoProcessCancelDMBuying       A       388   2007-10-16 17:34:25  2011-01-20 20:00:22
AutoAccept                      A        35   2007-10-15 21:02:11  2011-01-10 21:01:40
AutoProcessCancelDMHirePurchase A       860   2007-10-11 20:30:32  2010-12-26 00:43:40
AutoProcessCancelDMNotAid       A      1296   2007-10-11 21:50:59  2010-12-25 21:15:35
AutoProcessCancelDMHireContract A       374   2007-10-11 19:47:17  2010-12-25 21:01:17
AutoProcessCancelDM             A      2243   2007-10-11 22:10:14  2010-12-25 11:56:15
```

**Reading.** 18 distinct process names, not the 49 classes. Seven jobs are alive into **Feb 2026**
(AutoDue, CT3P020, AutoProcessCheckDebtAll, autoFine, AutoUpFine, AutoUpDiscount, stopdi).
The whole **บอกเลิก/เพิกถอน family (5 AutoProcessCancelDM* + AutoAccept) stopped between Dec 2010 and Jan 2011**;
`autoWater` stopped 2019-01-01; `estimation`/`estimationSP` stopped 2012. This is the first hard evidence for OQ-F1:
the repository has no schedule, but the log says which jobs a schedule still fires.
Answers OQ-F4 in the affirmative for `autoFine`: the gate row the six cancellation jobs read is still being written.

## V2 — autoFine gate rows per month (OQ-F4)

221 months, unbroken from 200710 to 202602. Last 6: 202602 = 19 runs / 50,104 · 202601 = 32 / 98,755 ·
202512 = 22 / 62,346 · 202511 = 17 / 50,125 · 202510 = 17 / 50,129 · 202509 = 17 / 48,316.
`autoFine` has never had a gap, so `isAutoFineRunning` is never the reason the cancellation jobs stopped.

## V3 / V3b — CL_STOCK_ITEM by STOCK_STATUS × DELETE_FLAG (OQ-E1, OQ-F6)

```
STATUS  DELETE_FLAG  ROWS
(null)  (null)         3520
0       (null)        21122     0       Y      93301
1       (null)        63371     1       Y      19889
2       (null)       354986     2       Y      54257
3       (null)         3421     3       Y         97
```
Total 613,964 rows. **167,544 rows carry `DELETE_FLAG='Y'` (ปรับลดหน่วยแล้ว) and still hold a live STOCK_STATUS** —
93,301 of them status `0` (ว่าง). This settles OQ-F6 as an observed condition, not a hypothesis.
3,520 rows have **no status at all**.

## V4 / SI — duplicate natural keys

`PROJ_ID + HOUSE_NO` duplicated in **16,334** groups.
`PROJ_ID + MODEL_CODE + HOUSE_NO`: 613,964 rows vs 613,620 distinct → **344 duplicate triples**.
Confirms OQ-F5 and the join guidance in `notes/06` §2.3 (use a `MAX()` scalar subquery).

## V5 — CL_ACCOUNT = 1,613 rows (OQ-F2). PM0I010 wipes and reloads this table.

## V6 — the "orphan" CL tables are not empty (OQ-F3)

CL_EDUCATION 10 · CL_MARITAL_STATE 5 · CL_INCOME 18 · CL_RELATION 9 · CL_PERSONALITY 4 ·
CL_PROJECT_H **1,200** · CL_PROJECT_GIS **975** · CL_SURVEY **992**.
The five code tables are populated master data with no screen; the three big ones hold real history/GIS/survey rows.

## V7 / V17 — CL_RUNNING (who really depends on it)

```
TABLE_NAME           FIELD_NAME     ROWS   SUM(RUN_NO)
CL_ALERT_MESSAGE     SEQ               1         1,202
CL_BUSINESS_PLACE    BP_CODE       1,439       254,960
CS_CONSENT_MASTER    CONSENT_ID        1            10
CS_CONSENT_PROFILE   PROFILE_ID        1             5
CS_CONSENT_TEMPLATE  TEMPLATE_ID       1             3
CT_CONTRACT          CONTRACT_NO   2,821       993,125
CT_CONTRACT_CODE     CONTRACT_CODE    22           233
```
**CT_CONTRACT has issued 993,125 contract numbers through CL_RUNNING** — confirms `notes/07` §8 item 5.
A third consumer appeared that no note had: the **CS_CONSENT_\*** tables (a newer module).

## V8 — CL_COUNTER_PAYMENT_CHANNEL per BP_CODE

1,704 rows over ~140 หน่วยงาน. Largest: `10000` = 121 · `36705`/`61702` = 30 · `73301` = 29.
**Dirty keys exist**: `สคจ.ส`, `บข.1`, `บข.3`, `บข1`, `เพชรบ`, and one blank `BP_CODE` — i.e. the screen has
accepted free text where a หน่วยงาน code was expected (2 rows each, 1 blank).

## V9 — PM_PURPOSE_ACC_OPEN (OQ-C7)

`11` รับชำระเงินค่าเช่า/เช่าซื้อ/Post-Finance · `21` รับเงินอุดหนุนจากหน่วยงานภาครัฐ · `22` รับเงินรายได้อื่นๆ ·
`23` รองรับดอกเบี้ยอัตราพิเศษ · `24` สนับสนุนโครงการ กคช. · `31` รองรับการจ่ายเงินอื่นๆ · `32` เงินสดย่อย ·
`99` กิจกรรมของ กคช. (ไม่รับรู้ในงบ).
**`88` does not exist** — the CL1I051 code path that special-cases `88` can never fire. OQ-C7 answered: dead branch.

## V10 / C8 — CL_BANK (OQ-E2, OQ-C1)

`CL_BANK` = **11,241 rows, every row `DELETE_FLAG` NULL** (no row was ever flagged deleted — consistent with
the wipe-and-reload design). `CL_BANK_BAK` = **5,659 rows** — half the size, i.e. a stale snapshot, not a live mirror,
so it is **not** a usable undo for a bad Refresh. Bank codes: 34 distinct, top `014` 1,346 · `006` 1,288 · `002` 1,203.

## V11 / DEAD — CL_BANK_BR (OQ-C4) → **drop CL1I060**

`select count(*) from cl_bank_br` → **ORA-00942: table or view does not exist**, and
`all_objects` has **no row** for `CL_BANK_BR`, `CL_EMP` or `CL_PROJECT_ITEM` under any owner.
Independent confirmation of `notes/06` §2.3: CL1I060 could never have run. Verdict **drop** stands.

## V12 — PM_MAPPING_BANK pairs

`1|H` 232 · `1|S` 322 · `2|H` 107 · `2|S` 116 · `NULL|H` 1 · `NULL|S` 1.
(`STATUS` `1` = ใช้งาน, `2` = ยกเลิก; `DR_CR` `S` = บัญชีหลัก, `H` = House bank — `notes/04` §labels.)
The S/H pairing holds but is **not** 1:1 (322 vs 232 on status 1): 90 accounts have an `S` row without its `H` row.

## V13 — CL_PROJECT.PROJ_STATUS (OQ-E13 + OQ-F8)

`00` Presale 44 · `04` เปิดให้ทำสัญญา **980** · `77` คืนพื้นที่ 1 · `88` Sunk Cost 116 · `99` ยกเลิก 225 · null 3 (total 1,369).
Labels are the schema comment's, per `notes/08` §4.2 — not inferred from the counts.
**`04` (เปิดให้ทำสัญญา) is the dominant value**, yet no CL screen sets it. The column moves, so it is real —
but whoever moves it is outside module CL. OQ-E13/F8 remains a genuine question, now with weight: 980 projects.

## V14 — CL_PROJECT.GO_LIVE_FLAG (OQ-B12)

null **762** · `S` 491 · `Y` 72 · `C` 41 · `A` 3. No value outside the documented set;
NULL is by far the commonest, confirming that `''` → NULL really is the storage form of "ระหว่างก่อสร้าง".

## V15 — CL_CANCEL_PROJ.CANCEL_STATUS (OQ-B8)

`1` = 42 · `2` = 22 (64 rows). Both codes are in real use, so the label conflict
(1 = ยกเลิกก่อสร้าง in SQL vs ยกเลิกโครงการ on screen) matters.

## V16 — CL_MESSAGE dump (OQ-B1) — text that exists nowhere in the repo

```
00001  บันทึกข้อมูลเรียบร้อยแล้ว
00009  ข้อมูลนี้มีผู้อื่นปรับปรุงไปก่อนแล้ว
00010  ข้อมูลที่เป็น Key ซ้ำกัน
00011  ไม่สามารถลบรายการหลักได้ กรุณาลบข้อมูลรายการย่อยก่อน
00012  ไม่สามารถบันทึกข้อมูลได้ เนื่องจากฐานข้อมูลมีปัญหา
00013  ไม่พบข้อมูล
00014  ไม่พบ บ้านเลขที่ กรุณาตรวจสอบ
00015  บ้านอยู่ระหว่างปรับปรุง
00016  บ้านไม่ว่าง
00017  ไม่สามารถสร้างรหัสลูกค้าได้ กรุณาตรวจสอบ
00018  โปรแกรมทำการตั้ง Due ประจำงวด เสร็จเรียบร้อยแล้ว
00019  เกิดข้อผิดพลาดในการ interface กับ SAP
00020  ไม่สามารถแก้ไข รายการนี้ได้
00021  ไม่สามารถรับส่วนลดได้ เนื่องจากเต็มจำนวน
00022  บ้านได้มีการตัดสต๊อกไปแล้ว
00023  มีข้อมูลแล้วในระบบ
00024  โครงการนี้ไม่สามารถบันทึก/แก้ไขข้อมูลได้ เนื่องจากอยู่ระหว่างดำเนินการจับสลาก
```
17 rows. The four codes the module resolves at runtime (00001 / 00009 / 00010 / 00013) all exist.

## C4 — master-table sizes (context for §1 prerequisites)

CL_TITLE 281 · CL_LOCATION 8,444 · CL_BUSINESS_PLACE 527 · CL_PROJECT 1,369 · CL_CANCEL_PROJ 64 ·
CL_STOCK_ITEM 613,964 · CL_MODEL 52,534 · CL_ALERT_MESSAGE 127 · CL_HOLIDAY 2,590 ·
CL_COUNTER_PAYMENT_CHANNEL 1,704 · CL_BANK 11,241.

## C5 — INITIAL_PROGRAM_CONFIG

`PostingDate = 20260201`. The single row 165 call sites depend on; it is set and current.

## C7/HOL — CL_HOLIDAY per year

2026 = **120** · 2025 = 126 · 2024 = 126 · … · 2006 = 106 (21 years, 2,590 rows).
The current year is loaded, so the ค่าปรับ batch prerequisite is satisfied.

## C6 / D3 / D3b — CL_ALERT_MESSAGE (OQ-D2, OQ-D3)

127 rows · **127 expired · 0 active today** · first `START_DATE` 2019-07-26 · last `STOP_DATE` 2026-02-28 ·
longest message **3,809 characters** (the 4000 limit has nearly been hit).
Rows with `START_DATE > STOP_DATE`: **0** — so the `Calendar.HOUR` defect (OQ-D3) has not produced
an inverted range; start hours are spread over 00–23 including 13–23, i.e. afternoon values were stored.
Note the purge has been off since 2017-11-09 (D-3) yet the table holds only 127 rows — the backlog is small.

## E1 — live (not-cancelled) stock per status (OQ-E1)

`0` 21,122 · `1` 63,371 · `2` 354,986 · `3` 3,421 · null 3,520. All four codes are in daily use.

## E9 — keyless master tables: no duplicates

CL_BUSINESS_PLACE 527/527 · CL_PROVINCE 77/77 · CL_AMPHUR 1,008/1,008 distinct.
CL_LOCATION is 8,444 rows over 1,005 distinct `LOC_CODE` — expected, `LOC_CODE` is not the whole key there.

## E6 — CL_MODEL identities

52,534 rows = 52,534 distinct `PROJ_ID|MODEL_CODE` = 52,534 distinct `PROJ_ID|MODEL_ID`. Both identities hold 1:1.

## E8 / OQ-B4 — the cascade reconciliation query

```sql
select count(*) from ct_contract c where not exists
 (select 1 from cl_model m where m.proj_id = c.proj_id and m.model_id = c.model_id);
```
→ **5,597 contracts point at a (PROJ_ID, MODEL_ID) that no longer exists in CL_MODEL** (out of 1,341,682, = 0.42 %).
This is the "has a re-key already half-completed" check from OQ-B4/OQ-E8. It is **not zero**, so the
migration needs a reconciliation step; it is small enough to be fixed row by row.

## B10 — `max()+1` key generators: no collisions today

CL_CANCEL_PROJ 64 rows / 64 distinct `PROJ_CANCEL_ID` · CL_STOCK_MODIFY_LOG 171 / 171 distinct `STOCK_LOG_PK`.
Low volume is why: both tables are written a few times a year.

## D13 — the `'A03 '` trailing-space defect, measured

`CT_STATUS_CODE` values: `A01` 121,874 · `A02` 33,479 · **`A03` 26,403** · `A04` 1,153,941 · `A05` 5,868 ·
`A06` 61 · `00` 37 · `A0` 2 · `0` 1 · null 16.
`select ... where ct_status_code like 'A03%'` returns **only `A03`, length 3** — no padded variant exists.
So `queryStatusHouseListCl`'s `NOT IN ('…','A03 ')` (`CLQueryUtils.java:3208, 3211`) **never matches**, and the
houses of **26,403 ติดตามหนี้ contracts are offered to CL5I030 as if they were free**. OQ-D13 answered: it is a live defect.

## D1 — CL5I030's status dropdown (OQ-D1)

The id-vs-code join (`ct.model_id = sti.model_code`, `ct.sub_model_id = sti.sub_model_code`) **does return rows**.
The dropdown is populated; OQ-D1 closed as "not a problem in production".

## CUST — CL4I010's working set

`CT_CONTRACT` 1,341,682 rows, of which **809 have no `CUST_CODE`**. That is the real size of the
"สร้างรหัสลูกค้า" backlog CL4I010 exists to clear.

## Not run / not answerable from the DB

- **OQ-C10** (ACCEPT_DATE/CLOSE_DATE stored CE vs BE): neither `CL_ACCOUNT` nor `PM_MAPPING_BANK` has those
  columns — CL1I051's date pair lives in a table the notes did not name. Carry as an IT question.
- **OQ-D14** (CL5I040 connection-pool exhaustion): not observable from table data; needs a server log.
- **OQ-D6** (report `.rpt` contents): needs Crystal report-server access, not the DB.
- **OQ-E3** (`queryClProject` duplicate alias / head-office branch): needs a request as a `BP_CODE_CENTER` user.
- **OQ-A7** (maxlength mismatches): a schema-column exercise for step 12 / the rewrite, not a user question.
