# CL Module SA — Step 8: Synthesis + state-model decision

Scope per `CL_module_SA_plan.md` step 8: end-to-end picture per business stage · cross-module map · condition/comparison matrix · status-code table · **the state-model decision** · commented-out inventory ordered by business impact · consolidated Open Questions.

This note is **synthesis, not new evidence**. Every fact below is already established in `notes/01`–`notes/07` with a `file:line` citation; where a statement is repeated here it carries its citation so that steps 10 and 11 can inline this file's tables without following pointers. Where a section only *summarises*, it cites the note section instead of the source.

REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`. Line numbers cite the original TIS-620 files.

---

## 0. What this step decides

Four things that later steps cannot decide for themselves:

1. **There is no module-wide state model** — §5. One state diagram is justified (`CL_STOCK_ITEM.STOCK_STATUS`) and it is not CL's own.
2. **The business-stage grouping** used by step 10 §3 and Appendix A — §1.
3. **The authorisation finding** — CL has no role, ownership or project-scope gate anywhere; access control is entirely the framework menu/programID layer — §3.2.
4. **The Open-Question triage** — 65 questions from steps 2–7 split into user decisions / live-DB checks / migration-scope calls, deduplicated — §7.

### 0.1 Correction to `notes/07` §1.4 — the two TA-Bank batch writers set `2`, not `0` (new: **F-8**)

`notes/07` §1.4 recorded B-10 (`ProcessTaBankUtils`) and B-11 (`ProcessTaBankFor01Utils`) as parameterised `stock_status = ?` without establishing the value, and §8's carry-forward implied they belonged with the `→ 0` writers. Both call sites were opened for this step:

| Site | Value | Verdict |
|---|---|---|
| `ProcessTaBankUtils.java:217-218` | `String stock = STRING_NUMBER_2;` → **`2` ตัดสต๊อค** | the class's **only live** `CL_STOCK_ITEM` write |
| `ProcessTaBankUtils.java:1323-1324` (`returnStock`) | `String status = STRING_NUMBER_1;` but the update is **commented out** (`// inLocal.updateClStockItem(materialNumber, status)`) | on a SAP `BAPI_GOODSMVT_CANCEL`, SAP is reversed and **Oracle is never restored** — the unit stays at `2` forever |
| `ProcessTaBankFor01Utils.java:314-315` | `String stock = STRING_NUMBER_2;` → **`2`** | live |
| `ProcessTaBankFor01Utils.java:1720-1722` (`returnStock`, called from `:1598`) | `String status = STRING_NUMBER_1;` → **`1`**, but the call passes **`contractId` where the method expects `materialNo`** | live yet ineffective — confirms **OQ-F7**: this rollback can never match a row |

Applied to §5.2 below. Two consequences for step 10's risk section: the บันทึกขาย/TA-Bank family is a `→ 2` actor, not a `→ 0` actor; and **neither TA-Bank class can undo its own stock cut** — one because the statement is commented out, the other because it is keyed on the wrong column.

---

## 1. End-to-end picture per business stage

CL is not a workflow. It is the system's configuration and master-data layer plus a small operational corner (group D). The stages below are the order in which the data must exist, not a process a user follows.

### 1.1 The five stages

| Stage | Thai name | Screens | What must be true when the stage ends |
|---|---|---|---|
| **1** | ตั้งค่าระบบและข้อมูลอ้างอิง | CL1I080 · CL0I010 · CL0I020 (+CL0I030 popup) · CL0I040 · CL0I050 · CL1I010 · CL1I090 · CL1I070 | `INITIAL_PROGRAM_CONFIG.PostingDate` is set; จังหวัด/อำเภอ, คำนำหน้าชื่อ, Business Unit, สช., หน่วยงาน and วันหยุด exist. Everything downstream — including SAP posting dates and the ค่าปรับ batch — depends on this stage. |
| **2** | เปิดโครงการและสร้าง stock | CL1I020 (+_1, _1_1, _1_2) · CL1I021 · CL1I022 · CL5I010 · CL5I020 | A `CL_PROJECT` row exists with its `CL_MODEL` / `CL_SUB_MODEL` grids, and `CL_STOCK_ITEM` has been **filled from SAP** (YMM008 → per-material YMM002). RE booking and CT contracting become possible. CL5I010/CL5I020 are the *repair* screens for this stage, run after the fact. |
| **3** | ตั้งค่าการเงินและช่องทางรับชำระ | CL1I050 · CL1I051 · CL2I010 · *(CL1I060 — dead, §6.1)* | `CL_BANK` is loaded from SAP; each NHA bank account exists as a paired `PM_MAPPING_BANK` S/H row (+ `CL_ACCOUNT`); every cashier PC is registered as a ช่องรับชำระ. Without stage 3 PM's รับชำระ program will not start (§2.4). |
| **4** | งานที่กระทบข้อมูลจริง | CL5I030 · CL5I040 · CL4I010 · CL3I010 (+_1, _2) | Corrections to live inventory and to contract customer codes have been applied, and any broadcast message is published. **This is the only stage where CL touches transaction data** (`notes/05` §0.2). |
| **5** | รายงาน | CL1R010 · CL1R021 · CL1R022 · CL1R051 | Criteria-only screens; the SQL lives in `.rpt` files on the Crystal report server, outside this repository (`notes/05` §5.1). |

Outside the stages: `testLOV` (inert harness), `test_ออก_Microsoft_Word` and `testBapi` (live SAP posting pages reachable from the production menu, `notes/05` §7–§8).

### 1.2 The life of one housing unit — the record flow that crosses every module

```
CL1I020 บันทึกโครงการ ──► SAP YMM008 + YMM002 ──► CL_STOCK_ITEM rows created
        (STOCK_STATUS derived by BapiUtils.getStatusHouse, BapiUtils.java:440-484)
              │
              ├──► RE จอง          → RE_CUST_BOOK        (RE writes STOCK_STATUS via CTQueryUtils, 5 sites)
              ├──► CT ทำสัญญา      → CT_CONTRACT         (CT writes STOCK_STATUS, 21 live sites)
              ├──► PC ราคา/เช่า    → PC_*                (PC writes STOCK_STATUS + MAT_TYPE)
              └──► PM รับชำระ      → PM_BILL / PM_DAILY_PAYIN
              │
        CL5I030 แก้ไขสถานะบ้าน  ──► STOCK_STATUS 0↔1 + SAP goods movement 343/344
              │   (can be overwritten at any time by 10 batch classes — notes/07 §1.4)
              │
        CL5I040 ปรับลดหน่วย    ──► DELETE_FLAG='Y'  (soft; row keeps its STOCK_STATUS,
              │                     creating the duplicate natural-key twins — notes/06 §2.3)
        CL1I022 บันทึกยกเลิก   ──► CL_CANCEL_PROJ.CANCEL_STATUS 1/2
              │                     └─► CT decodes it as PO_REASON_CODE P62/P63
              │                          (CTQueryUtils1.java:6049, 6058, 6067)
              └──► CL1R022 รายงานโครงการยกเลิก/ปรับลดหน่วย
```

Two structural facts fall out of this flow and drive the rest of the document:

- **CL creates the record and then loses control of it.** After `CL_STOCK_ITEM` is written by CL1I020, its status column belongs to everyone: 21 distinct writers across CT, PC, RE, OD, IN, DM and batch, of which exactly **one** is a deliberate user action in CL (`notes/07` §1.4, §2.2).
- **CL's own edits are gated on other modules' data.** Every destructive CL action asks CT and RE for permission — `cl1I020QueryCkDataTbCtContract:1412`, `cl1I020QueryCkDataTbReCustBook:1458`, `queryCountIsActive:2360` — so CL cannot be migrated or tested without CT/RE data present (`notes/07` §6).

### 1.3 Where CL stops being master data

Groups A–C are reference tables with CRUD screens. Group D is different in kind, and step 10's risk section must say so:

| Screen | What it actually is |
|---|---|
| CL4I010 | a mass data-repair tool whose row set is chosen by a **free-text SQL fragment typed by the user** (`CTQueryUtils1.java:100`) and then posted to SAP contract by contract |
| CL5I030 | a manual override of a status column that ten batch jobs also write, with an **unrecoverable** Oracle-then-SAP sequence (no shared transaction, `notes/05` §2.5) |
| CL5I040 | a soft delete with **no `USER_ID` stamp** and one pooled connection leaked per ticked row (`CLQueryUtils.java:3372, 3381`) |
| CL3I010 | a system-wide broadcast whose popup also renders three **live-computed CT/PM messages** built from ~27 tables and views (`CLQueryUtils.queryAlertMessage2:320-552`) |
| `test_ออก_Microsoft_Word` | posts a hardcoded committed SAP goods movement and runs the บันทึกขาย process on any typed contract id; produces **no Word document** (`notes/05` §7) |
| `testBapi` | 15 of its 34 pages post to SAP — create customer, post/reverse receipts, clear line items, block/release stock (`notes/05` §8) |

---

## 2. Cross-module map

Full evidence in `notes/07` §7 (matrix), §2.1 (volumes), §8 (impact). Condensed here for steps 10 §1 and 11 §1.

### 2.1 The shape in one paragraph

CL owns 21 tables and CL's own code accounts for **5.6 %** of the 3,673 CL-table references in the application (`nha/cl` 207 vs `nha/ct` 1,429, `nha/re` 465, `nha/pm` 329, `nha/dm` 266, `nha/pc` 231, batch 215). **120 of the 288 system-wide LOV definitions** in `WEB-INF/xml/sqlLov.xml` read a CL table, and those are XML, so a column rename fails at runtime, not at compile time. CT is CL's heaviest consumer by a factor of seven; a change to `CL_PROJECT` / `CL_MODEL` / `CL_SUB_MODEL` is a CT change first and a CL change second.

### 2.2 Five distinct coupling mechanisms — they must be drawn differently

| # | Mechanism | Example | Why it matters |
|---|---|---|---|
| 1 | **Direct SQL** into a CL table from another module | `CT3I090_6Action.java:344, 346` updates `CL_STOCK_ITEM` keyed on `PROJ_ID + HOUSE_NO` | invisible to CL; no CL code involved |
| 2 | **Calling a CL Java method** | `CTQueryUtils` and `CLQueryUtils.UpdateCLStockItem` from `CT3I310Action`; `ODQueryUtils.java:2105` → `cl1I050QueryClBank` | 91 call sites of `CLQueryUtils.` outside `nha/cl` (`notes/06` §8.1) |
| 3 | **Calling a CL EJB method that exists only for another module** | `CLCtrlBean.saveClStockItemPC5I030:1741`, `deleteClStockItem:1787`, `saveClModelRE1P060:2090`, `updateStockStatusClStockItem:1959`, `updateProjStatusClProject:2168` | seven methods in CL's session bean belong to PC / RE / DM / RD / bapiUtil (`notes/06` §10) |
| 4 | **Using a CL entity bean** | `AbstractDCSSessionBean.getNextRunningNo:267-287` writes `CL_RUNNING`; it is the base class of all 13 session beans | **`CT_CONTRACT.CONTRACT_NO` is generated from `CL_RUNNING`** (`CTCtrlBean.java:21905, 21953`) |
| 5 | **The arbitrary-SQL gateway** | `CtrlUtils.selectString` / `forExecuteUpdate` → `CLCtrlBean:1110 / :1088` | PM's รับชำระ resolves its own counter channel through it (`PM2I010Action.java:1130`) — path (f) is load-bearing, not merely an exposure |

### 2.3 Top of the "what breaks if CL changes" list

Full list, ten items: `notes/07` §8. The five that decide migration sequencing:

1. `CL_PROJECT` key/column rename → 1,002 references across every module + 36 LOVs + two views.
2. `CL_STOCK_ITEM.STOCK_STATUS` code-set change → 21 writers in 7 modules + batch must change together.
3. Dropping `CtrlUtils.selectString` / `forExecuteUpdate` → PM รับชำระ stops.
4. Truncating `CL_AUTO_PROCESS_LOG` → six บอกเลิก/เพิกถอน batch jobs stop **silently** (`ProcessCancelDMUtils.isAutoFineRunning:6739`).
5. Truncating `CL_RUNNING` → CT re-issues contract numbers.

### 2.4 Prerequisites — master data that must exist before other work is possible

This table is the source for step 10 §1's Prerequisites block and step 11 §1's "what to prepare / exact message when missing". Messages are **verbatim**.

| What must exist | Maintained on | Consumer that fails | Exact message / observable failure | Site |
|---|---|---|---|---|
| A ช่องรับชำระ row for this PC's MAC | CL2I010 | PM รับชำระ (10 cashier screens) | **ไม่สามารถใช้งานโปรแกรมรับชำระ เนื่องจากยังไม่กำหนดช่องรับชำระ ถ้ามีข้อสงสัย กรุณาติดต่อผู้ดูแลระบบงาน** | `PM2I010Action.java:1136-1137` |
| `INITIAL_PROGRAM_CONFIG` row `PostingDate` | CL1I080 | 165 call sites of `getPostDate` (ct 99, process 23, pm 4, pc 3, in 3, od 2, cl 2) | log only: `เกิดข้อผิดพลาดในการกำหนดค่า PostingDate : กรุณาตรวจสอบ`, and the method returns `null` | `NhaDateTimeUtil.java:1607-1614` |
| `CL_BANK` populated | CL1I050 Refresh (SAP only — no hand entry exists) | `bankLov` / `bankBrLov`, CL1I051, PM payin/bill, OD import | **none** — an empty SAP payload wipes the table and still reports `ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว` | `CLCtrlBean.java:917-947`, `CL1I050Action.java:83` |
| `CL_STOCK_ITEM` rows for the project | CL1I020 save, filled from SAP | RE booking, CT contract, PC pricing | **none** — SAP failure is swallowed by an empty `catch` and the project saves with zero houses | `CL1I020_1Action.java:262-263` |
| `CL_MESSAGE` rows for codes 00001/00009/00010/00013 | *(no screen — DB table)* | every `NhaAction.handleException` call in the module | blank / missing alert text | `CLCtrlBean.queryErrorMsg:1141-1160` |
| `CL_HOLIDAY` for the year | CL1I070 | ค่าปรับ batch (`AutoProcessFine`, `ProcessFineUtils1`) | fines silently computed across non-working days | `notes/07` §1.2 |
| `CL_AUTO_PROCESS_LOG` row `process_name='autoFine'` | *(written by batch only)* | 6 บอกเลิก/เพิกถอน jobs | **none** — `runAutoFine` is false and the job ends | `AutoProcessCancelDM.java:192-199` |
| `CL_PROJECT.PROJ_STATUS = '04'` | *(no setter exists in CL — see OQ-E13/OQ-F8)* | CL1I020_1's "แตก phrase" LOV; `nha/bu/buView.jsp` dashboard | empty LOV / empty dashboard, no message | `PrepareCL1I020_1Action.java:185`, `buView.jsp:50-72` |
| `CL_BUSINESS_PLACE.BA_CODE` (used as SAP *plant*) | CL1I010 | `BapiYmmUtil.prepareCallBapiYmmI011:137` | SAP call built with a null plant | `BapiYmmUtil.java:120-138` |
| `CL_TITLE`, `CL_LOCATION` (AMP_CODE='00') rows | CL0I040, CL0I020 | CL4I010's SAP customer payload | logged only; `titleName1` / province name sent as null | `CL4I010Action.java:131, 142` |

---

## 3. Condition / comparison matrix

Columns per the plan, plus the **"who else writes this table"** column required by step 7's carry-forward (`notes/07` §11).

### 3.1 Screens that write

| Screen | Thai (deployed menu) | ผู้ใช้ที่แก้ไขได้ | Project / business gate | SAP | Tables written | Downstream effect | Who else writes those tables |
|---|---|---|---|---|---|---|---|
| **CL0I010** | ที่อยู่ กคช. | any user with the menu | none | — | `CL_NHA` (I/U/**physical D**) | CT reads it | nobody |
| **CL0I020** | ข้อมูลสถานที่ (จังหวัด, อำเภอ) | any | none | — | `CL_LOCATION` (I/U; **delete code commented out**, `CL0I020Action.java:34-72`) | common, ct, dm, np, pm, process, re | nobody (but `CL_AMPHUR`/`CL_PROVINCE` are a rival master — §6.1) |
| **CL0I040** | คำนำหน้าชื่อ | any | none | — | `CL_TITLE` (I/U/**D**) | the most widely read CL table — 10 modules, 27 LOVs | nobody |
| **CL0I050** | ข้อมูล Business Unit | any | none | — | `CL_BUSINESS_AREA` (I/U/**D**, multi-row since the guard was commented out) | dm, np, pm, re | nobody |
| **CL1I010** | ข้อมูลรหัส สช. | any | none | — | `CL_BUSINESS_PLACE` (I/U; **ลบ has no implementation**, `CL1I010Action.java:37-60`) | 10 modules; `BA_CODE` is the SAP plant | nobody (table has **no declared PK** — `notes/06` §2.3) |
| **CL1I020** | ข้อมูลโครงการ | any | delete blocked if `RE_CUST_BOOK` or `CT_CONTRACT` has a row (`CLQueryUtils.java:1412, 1458`); grid deletes blocked per model/ทำเล | **YMM008 + per-material YMM002** on save; failure silently swallowed | `CL_PROJECT`, `CL_MODEL`, `CL_SUB_MODEL`, `CL_STOCK_ITEM` (I/E; **physical cascade delete**, `CLCtrlBean:1694-1738`) | every module — this is where projects and units are born | `CL_MODEL`: RE (`RE1P060Action:191`). `CL_STOCK_ITEM`: CT, PC, RE, OD, IN, DM, 10 batch classes |
| **CL1I021** | บันทึกข้อมูลโครงการรับผิดชอบ ฝ่าย บข. | any; LOV hardcoded to `BP_CODE in ('36400','36500','36600','36700')` | cannot create, cannot delete | — | `CL_PROJECT.SALE_AGENCY`, `.POST_AGENCY` only | CL1R021; consumer otherwise unidentified | nobody |
| **CL1I022** | บันทึกข้อมูลโครงการยกเลิก/ปรับลดหน่วย | any; `BP_START` auto-filled from the logged-in user's org (`CLQueryUtils.java:3742`) | PDF attachment mandatory, exactly one file | — | `CL_CANCEL_PROJ`, `CL_CANCEL_PROJ_H`, `FW_FILE` | **CT** decodes `CANCEL_STATUS` → `PO_REASON_CODE` P62/P63 (`CTQueryUtils1.java:6049, 6058, 6067`); CL1R022 | nobody |
| **CL1I050** | ข้อมูลธนาคาร | any (Refresh button only — no hand entry exists) | none | **BAPI_ZAP_I_004**, inbound | `CL_BANK` — **`DELETE FROM Cl_BANK` then re-insert** (`CLCtrlBean.java:917`) | `bankLov`/`bankBrLov`, CL1I051, PM, OD (OD's copy is **cached at server start**) | nobody |
| **CL1I051** | ข้อมูลบัญชีธนาคาร การเคหะ | any | purpose `31` requires วงเงินสดย่อย; purpose `99` writes no `CL_ACCOUNT` row | — | **`PM_MAPPING_BANK`** (S+H pair), `CL_ACCOUNT` (insert only), `FW_FILE` | PM bill / daily-payin / BNK_CONFIG, OD, 5 LOVs, CL1R051 | **`CL_ACCOUNT` is wiped and reloaded by PM0I010** (`PMCtrlBean.deleteAllClAccount:6039`) |
| **CL1I070** | ข้อมูลวันหยุด | any | none | — | `CL_HOLIDAY` (I/U/**D**) | **the ค่าปรับ batch** — shifts every contract's fine calculation | nobody |
| **CL1I080** | กำหนดค่าเริ่มต้นระบบ | any | `PostingDate` cannot be deleted (`ห้ามลบรายการ PostingDate ออกจากระบบ`) | — | `INITIAL_PROGRAM_CONFIG` + **ServletContext + a JVM static** | 165 `getPostDate` call sites — moves the SAP posting date system-wide, live, without redeploy | nobody |
| **CL1I090** | ข้อมูลหน่วยงาน | any | **no mandatory-field and no duplicate check at all** | — | **`FW_ORGANIZATION`** (I/U/**physical D**) — a framework table | authen, ct, pc, pm | framework (module `authen`) |
| **CL2I010** | กำหนดช่องรับชำระที่ counter | any | MAC must be unique **system-wide** (the per-หน่วยงาน predicate is commented out, `CLQueryUtils.java:1241`) | — | `CL_COUNTER_PAYMENT_CHANNEL` (I/U/**physical D**) | **gates PM's whole รับชำระ program** on 10 screens | nobody |
| **CL3I010** (+_1) | แจ้งเตือนผู้ใช้ | any | message ≤ 4000 chars of generated HTML | — | `CL_ALERT_MESSAGE` (I/U/**physical D**) | **every logged-in user of every module** | purge lived in CT and is now unreachable (`CTQueryUtils1:9175`) |
| **CL4I010** | สร้างรหัสลูกค้าในสัญญา | **any user with the menu can repost any contract in the database** (`notes/05` §1.6) | none — the row set is a user-typed SQL fragment | **BAPI_ZAR_I_001 / _002 / _003** (create/update customer) | **`CT_CONTRACT.CUST_CODE`**, `CT_DUE_LOG`, `D:/ct_offline_messages/create_cust_error.txt` | every CT/PM/DM process keyed on `CUST_CODE`; SAP AR | CT itself |
| **CL5I010** | แก้ไขแบบบ้าน | any | new material must exist in stock; active contract allowed **only if MAT_TYPE matches** (`CLQueryUtils.java:2330, 2360`) | **YMM002** (read) | 25 tables across RE / PC / CT / DM / CL + `CL_STOCK_MODIFY_LOG` | rewrites `MODEL_ID` / `MATERIAL_NUMBER` in four other modules, **non-atomically** | the same tables' owning modules |
| **CL5I020** | แก้ไขทำเล ชั้น | any | any active contract **blocks outright**; SAP chooses the new ทำเล, not the user | **YMM002** (read) | ~23 tables across CT / DM / PC / CL + `CL_STOCK_MODIFY_LOG` | rewrites `SUB_MODEL_ID`, non-atomically; step 2.4 of the cascade is missing (`notes/06` §3.4) | same |
| **CL5I030** | แก้ไขสถานะบ้าน(เช่าเหมา) | any | `MAT_TYPE='ZREN'` + a SAP stock check; `contract_no` position 7-8 = `04` (สัญญาเช่าเหมา); `0↔2` refused | **BAPI_YMM_I_002** then **BAPI_GOODSMVT_CREATE 343/344** (posted, uncoupled from the Oracle write) | `CL_STOCK_ITEM.STOCK_STATUS` = 0/1 only — **no `USER_ID`, no `LAST_DATE`** | RE booking, CT contracting, PC, OD, batch | **20 other writers** — CT (21 live sites), PC, RE (5), OD, IN, DM, 10 batch classes |
| **CL5I040** | ปรับลดหน่วย (ยกเลิก Stock) | any | only rows with **no live contract** (`where CONTRACT_TYPE1 is null`) | — | `CL_STOCK_ITEM.DELETE_FLAG='Y'`, `LAST_DATE` — **no `USER_ID`** | removes the unit from every module's stock view; creates the duplicate natural-key twins | CL5I010 cascade step 2.25; SAP MM sync. **No batch writer checks `DELETE_FLAG`** |

### 3.2 Authorisation — the finding

**No CL Action performs a role check, an ownership check or a project-scope check.** Two independent confirmations: steps 2–5 traced every screen's guards individually and found none (stated explicitly for CL4I010 at `notes/05` §1.6 — *"No status column, no ownership check, no project gate, no user-role check — any user who can open the menu entry can repost any contract in the database"*), and a sweep of all 105 files under `nhaWEB/src/nha/cl/` for `getRole|hasRole|hasPermission|getPermission|isAdmin|checkAuth` returns **zero matches**. Access control exists only at the framework layer: each screen registers a `programID` and inherits an `FWStandard` permission row, whose contents are not in the repository (`notes/01` §2 — `TestWord.jsp:7,10` registering itself under `CL0I030`'s programID is the proof that this layer exists and that it is per-programID).

The only user-derived scoping anywhere in the module:

| Screen | What is derived from the logged-in user | Site |
|---|---|---|
| CL1I022 | `BP_START` (หน่วยงานผู้เริ่มเรื่อง), readonly on screen | `CLQueryUtils.queryBpShortName:3742` |
| CL3I010_2 | the whole auto-message scope, via a four-branch `substr(bpCode, …)` test | `CLQueryUtils.java:391-404, 477-494` |
| CL1I021 | *(none — but its two LOVs are hardcoded to four `BP_CODE` values)* | `PrepareCL1I021_1Action.java:99-142` |
| *(PM, not CL)* | PM2I010 uses the **logged-in user's** `BP_CODE`, not the one shown on CL2I010 | `PM2I010Action.java:1105` |

Consequences for the rewrite, to be raised with the users (OQ-G1, §7): CL4I010 can repost any contract in the database, CL1I080 can move the accounting date for the whole system, CL1I050 can empty the bank master, and `test_ออก_Microsoft_Word` / `testBapi` can post to SAP — all with nothing but menu access.

### 3.3 Read-only and criteria-only screens

| Screen | Thai | Reads | Note |
|---|---|---|---|
| CL1R010 | รายงานการตรวจนับสินค้าประจำปี | `.rpt` on the report server | `reportType` 1/2/3 → `CL1R010` / `_1` / `_2`; แบบบ้าน+บ้านเลขที่ criteria commented out (D-11) |
| CL1R021 | รายงานข้อมูลโครงการรับผิดชอบ ฝ่าย บข. | idem | 9 unused `promptp_*` fields inherited from CT1R181 |
| CL1R022 | รายงานข้อมูลโครงการยกเลิก/ปรับลดหน่วย | idem | reporting counterpart of CL1I022 + CL5I040 |
| CL1R051 | รายงานบัญชีธนาคาร การเคหะ | idem | **three leftover debug `alert()`s fire on every submit** (`CL1R051frm.jsp:135-137`) |
| testLOV | ทดสอบ LOV ตัวใหม่ | 15 LOVs | verified inert: no table, no save button, no write path |

All four reports run with **no filter at all** — every `validateForm()` required-field check is commented out (D-12).

### 3.4 The two SAP-posting "test" screens

| Screen | Gate | SAP effect | Site |
|---|---|---|---|
| `test_ออก_Microsoft_Word` | none | ประมวล runs `ProcessHpSaleUtils.processHpSaleCheckOverPrinciple` (บันทึกขาย) on any typed contract id; **any other button** posts a hardcoded committed goods movement (material `I48007042100100027`, move type `982`) | `TestWordAction.java:105, 138`; `PMCtrlBean.java:4322-4370` |
| `testBapi` (menu `Bapi`) | none | 15 of 34 pages post — create customer, post/reverse receipts, clear line items, create material, block/release stock, post/cancel goods movements — **without any of CL5I030's guards** | `notes/05` §8 |

### 3.5 Menu-commented screens

| Screen | Thai | Why it is off the menu | Still reachable? | Migration verdict |
|---|---|---|---|---|
| **CL0I030** | รหัสอำเภอ | standalone maintenance withdrawn | **YES** — its add popup is embedded in 9 other-module JSPs (RE ×7, IN1I040, PC5I040) | **live**; must be migrated or the อำเภอ popup breaks in RE/IN/PC. Raises the dual-master question (§6.1) |
| **CL1I030** | แบบบ้าน/อาคาร | its EJB write path was gutted — all three branches of `saveClModel:799-839` are commented out → NPE | direct URL only | **drop**; superseded by CL1I020_1_1 and CL5I010 |
| **CL1I040** | ทำเล/ชั้น | `saveCLSubModel` was removed from the local interface, remark `//End CL1I040 24/06/2005` | direct URL only | **drop**; superseded by CL1I020_1_2 and CL5I020 |
| **CL1I060** | สาขาธนาคาร | **its table does not exist in the database** — `CL_BANK_BR` is absent from both dumps and from live `all_objects` (`notes/06` §1.5). Branch is a column set inside `CL_BANK`. Code is fully alive | direct URL only | **drop**; could never have run |

---

## 4. Status and code tables

### 4.1 `CL_STOCK_ITEM.STOCK_STATUS` — the module's only real status column, and three vocabularies for it

The database's own column comment is the authority and it matches CL5I030:

> `comment on column CL_STOCK_ITEM.STOCK_STATUS is 'สถานะ Stock (0= ว่าง, 1=จอง/เช่า, 2=ตัดสต๊อค, 3= ซ่อมปรับปรุง)'` — identical in both dumps.

| code | schema comment (**use this**) | CL5I030 dropdown + grid | CL5I040 grid | `getStatusHouse` log text | `getStatusHouse` javadoc |
|---|---|---|---|---|---|
| `0` | ว่าง | ว่าง | ว่างพร้อมขาย | บ้านว่าง พร้องขาย *(typo verbatim)* | บ้านว่าง |
| `1` | จอง/เช่า | จอง/เช่า | **ไม่ว่าง** | บ้านไม่ว่าง มีการเช่า หรือ จอง | บ้านไม่ว่าง |
| `2` | ตัดสต๊อค | ตัดสต๊อค | ตัดสต๊อค | บ้านมีตัด stock | **บ้านโดน block** |
| `3` | ซ่อมปรับปรุง | ซ่อมปรับปรุง *(grid only — excluded from the dropdown)* | **ว่างไม่พร้อมขาย** | บ้านมีการปรับปรุง | ปรับปรุง |

Sites: `CLQueryUtils.java:3147` (dropdown, `<> '3'` filter at `:3152`), `:3186` (CL5I030 grid), `:3311` (CL5I040 grid); `BapiUtils.java:440-484`.

Three defects to carry into step 10, all already evidenced:

- `getStatusHouse` **fails open**: `statusHouse = 0` with no `else`, so any UR/QI/BL combination outside the four rows becomes `0 = ว่าง` (`BapiUtils.java:442`). The sibling `getStatusHouseAddCouseEtc:499-524` adds `else statusHouse = 4`, but CL1I020 calls the fail-open variant.
- The javadoc and the log disagree for `2`, and the "blocked" bucket actually yields `1`, not `2`.
- CL5I030's dropdown cannot select `3`, yet its own grid decodes `3` — and `CL_STOCK_ITEM_CHANGE`'s schema comment (`…เก็บ สถานะการเปลี่ยนแปลง สถานะ stock จาก 0 เป็น 3 หรื่อ จาก 3 เป็น 0`) proves `0 ↔ 3` is a real, tracked transition performed elsewhere.

### 4.2 Full status-column table

| Column | Values (authority) | Who SETS | Who CHECKS | Dual meanings / notes |
|---|---|---|---|---|
| `CL_STOCK_ITEM.STOCK_STATUS` | `0` ว่าง · `1` จอง/เช่า · `2` ตัดสต๊อค · `3` ซ่อมปรับปรุง (schema comment) | **CL5I030 (`0`/`1` only)**; CT 21 live sites via `CTQueryUtils.updateStockItemByStatus:4820` + `CTQueryUtils1:25843` + `CT3I090_6Action:344,346`; PC (`PCQueryUtils:3319`, `PC4I010_1Action:252`); RE 5 sites; OD (`ODQueryUtils:1652`); IN (`INCtrlBean:1734`); DM (`DM1I070_1Action:150`); **10 batch classes** B-1…B-12 | CL5I030/CL5I040 grids; the startup-cached dropdown; RE/CT booking availability; `buView.jsp` dashboard | **three Thai vocabularies** (§4.1). `2` is written only by CT and by the บันทึกขาย batch; `3` only by PC and batch — **no CL screen ever writes `2` or `3`** |
| `CL_STOCK_ITEM.DELETE_FLAG` | `'Y'` = ถูกลบจาก MM แล้ว (schema comment) | CL5I040 (`:3369`); CL5I010 cascade step 2.25 (`:2670-2673`); SAP MM sync | every stock query must filter it | **no batch writer honours it** (`notes/07` §1.4) → a cancelled unit can be given a live status again. Creates the duplicate natural-key twins |
| `CL_STOCK_ITEM.MAT_TYPE` | `ZREN` เช่า · `ZSEL` เช่าซื้อ · `Z050` ที่ดินแปลงว่าง · `Z060` พื้นว่างให้เช่า (schema comment) | SAP (via CL1I020); PC (`PCQueryUtils.java:2908`) | CL5I010's guard, CL5I030's `ZREN`-only rule | — |
| `CL_STOCK_ITEM.RENT_FLAG` | `I` หารายได้ · `G` รัฐสวัสดิการ (schema comment) | **nowhere in CL** | **nowhere in CL** | orphan column — OQ-E11 |
| `CL_PROJECT.PROJ_STATUS` | `00` Presale · `01` โครงการใหม่รอจับสลาก · `02` กำลังดำเนินการจับสลาก · `03` เปิดให้ทำสัญญานอกสถานที่ · `04` เปิดให้ทำสัญญา · `77` คืนพื้นที่ · `88` Sunk Cost · `99` ยกเลิก (schema comment) | **only `CLCtrlBean.updateProjStatusClProject:2168`, hardcoded `'02'`, called from module RD** (`RD1I010_1_1Action:127`) | CL1I020 search filter; `PrepareCL1I020_1Action:185` phrase LOV (`='04'`); `buView.jsp:50-72` (`='04'`) | **8 codes, 1 setter, 1 value.** `03`/`04`/`77`/`88`/`99` have no setter anywhere. The javadoc says the guard is `= '01'`, the SQL says `in ('00','01')` |
| `CL_PROJECT.GO_LIVE_FLAG` | new: `null` ระหว่างก่อสร้าง · `Y` ก่อสร้างแล้วเสร็จ · `A` ส่งมอบแล้ว · `S` บรรจุเข้าอยู่อาศัยแล้ว · `C` ยกเลิกโครงการ | CL1I020_1 (`GO_LIVE_FLAG:530-541`) — screen shows `00`-`04`, code stores `''`/`Y`/`A`/`S`/`C` | `CLQueryUtils.java:850` — DECODE maps *anything else*, incl. NULL, to `00` | **genuine dual meaning**: the schema comment records the old semantics (`null` = ยังไม่พร้อมใช้งาน, `Y` = ใช้งานในระบบ FE). Historical rows may carry either — OQ-E12 |
| `CL_PROJECT.PROJ_TYPE` | `01` เอื้ออาทร · `02` เคหะชุมชน · `03` ปรับปรุงชนชน *(typo verbatim)* · `04` โครงการพิเศษ | CL1I020 | search filter; `V_CL_PROJ_TYPE`; `BapiYmmUtil` | `SUB_PROJ_TYPE` has its own 6-code set (schema comment) |
| `CL_CANCEL_PROJ.CANCEL_STATUS` | `1` · `2` | CL1I022_1 on **insert only** (`InsertClCancelProj:3866-3875`); `UpdateProjCancelDoc:3838` never touches it | `queryCancelProject:750` display; **CT** → `PO_REASON_CODE` `1→P62`, `2→P63` | **SQL and screen disagree**: DECODE says `1` ยกเลิกก่อสร้าง / `2` ปรับลดหน่วย; the radio labels say `1` ยกเลิกโครงการ / `2` ปรับลดหน่วยก่อสร้าง (OQ-B8) |
| `CL_LOCATION.LOC_STS` | stored `A` / `C` | CL0I020_1 | `CLQueryUtils.java:597` maps `C`→`ยกเลิก`, else `ปกติ` | `PrepareCL0I020_1Action:85` converts back by comparing the **Thai display word** `"ปกติ"` — brittle |
| `CL_HOLIDAY.HOL_TYPE` | `0` วันเสาร์ - อาทิตย์ · `1` วันหยุดนักขัตฤกษ์ | CL1I070_1 | display; the ค่าปรับ batch reads the table | `CL1I070frm.jsp:108, 112` |
| `CL_BANK.DELETE_FLAG` | whatever SAP's `DELFLAG` contains | `cl1I050SaveClBank:938` — unvalidated, straight from the BAPI | `cl1I050QueryClBank:1935` | **the query replaces the raw value with the Thai words ยกเลิก/ปกติ inside the bean** (`:1985-1987`), so OD's consumer receives display text, not a flag |
| `PM_MAPPING_BANK.STATUS` *(PM table, written by CL1I051)* | `0` ไม่รับรู้ · `1` ใช้งาน · `2` ยกเลิก | CL1I051_1 | `queryBankAcc:3907`; CL1R051 (`3` = ทั้งหมด, report-only) | **PM-owned column with a CL-owned maintenance screen.** Include it in the CL doc with that ownership note; it is not part of CL's state model |
| `PM_MAPPING_BANK.BANK_TYPE` | `S` ออมทรัพย์ · `C` กระแสรายวัน · `T` ฝากประจำ | CL1I051_1 | `:3903`; CL1R051 (`A` = ทั้งหมด) | same |
| `PM_MAPPING_BANK.DR_CR` / `MAPPING_ID` / `PURPOSE_TYPE` | `S`/`H` paired rows · `I9991`/`I9992` hardcoded, `N####` for purpose 99 · `31` requires วงเงินสดย่อย, `99` writes no `CL_ACCOUNT`, `88` **client-side only** | CL1I051_1 (`CLQueryUtils.java:4269-4277`) | PM | every non-99 account shares one `MAPPING_ID` — OQ-C3 |
| `CT_CONTRACT.CT_STATUS_CODE` *(read-only gate)* | `A01` / `A03` / `A05` = สัญญา active, as far as CL is concerned | CT | `queryCountIsActive:2369` (correct); CL5I030 `:118-119` (**a tautology — the guard is inert**); `queryStatusHouseListCl:3208, 3211` writes `'A03 '` **with a trailing space** | one module, three spellings of the same rule |
| `CL_STOCK_MODIFY_LOG.CHANGE_TYPE` | `'1'` = CL5I010 · `'2'` = CL5I020 | `insertCLChangeLog` (`CL5I010Action:85`, `CL5I020Action:93`) | audit only — nothing reads it in CL | the module's only audit table |

### 4.3 Columns that look like statuses and are not

| Column | What it really is |
|---|---|
| `CL_PROJECT.INTERFACE_STATUS` | `รหัสโครงจากระบบเก่า OLD_PROJECT` (schema comment). CL1I020 additionally overloads it: the **parent PROJ_ID** for a "แตก phrase" child, otherwise this project's own **PROJ_CODE** (`CL1I020_1Action.java:242-249`) — two key spaces in one column. Rename it in the new model. |
| `CL_BANK.DELETE_FLAG` | SAP's cancellation flag, not an NHA state (§4.2). |
| `saveFlag` `I` / `U` / `D` / `E` | a **persistence** instruction, not data. `D` is always a physical `DELETE` — no CL `save*` method turns it into a flag update (`notes/06` §4.1). `E` = update-with-optimistic-lock, used once (`cl1I020SaveTbClProject:1537`). |
| `flagSaveTable` `I` / `E` / `Q` / `D` | a **client-side grid** state machine on CL1I020_1_1/_1_2. Here `D` means "a new row that was re-edited" and becomes an **insert** — the opposite of the server-side `D` (`CL1I020_1_1Action.java:66-93`). Any reader who assumes one flag vocabulary will misread this screen. |

---

## 5. DECISION — the state model

### 5.1 The decision

> **CL has no module-wide state model, and the module doc must say so explicitly rather than invent a lifecycle diagram.**
>
> **Exactly one state diagram is justified: `CL_STOCK_ITEM.STOCK_STATUS`** — and CL is one writer of twenty-one, so it must be drawn as a *shared* state machine with the actor named on every transition.

Reasons, each already evidenced:

1. **CL's tables are reference data with no lifecycle.** Of the 21 CL-owned tables (`notes/06` §1.1), only `CL_STOCK_ITEM` has a status column that changes over the life of a row. `CL_NHA`, `CL_TITLE`, `CL_BUSINESS_AREA`, `CL_BUSINESS_PLACE`, `CL_HOLIDAY`, `CL_MODEL`, `CL_SUB_MODEL`, `CL_BANK`, `CL_COUNTER_PAYMENT_CHANNEL`, `CL_ACCOUNT` and `INITIAL_PROGRAM_CONFIG` are created, edited and (mostly physically) deleted — three verbs, no states.
2. **`CL_PROJECT.PROJ_STATUS` is not a CL state machine.** Eight codes, but only one setter in the entire application, hardcoded to `'02'`, and it lives in module **RD** (`RD1I010_1_1Action:127` → `CLCtrlBean:2168`). No CL screen sets it. Codes `03`/`04`/`77`/`88`/`99` have no setter anywhere — yet `buView.jsp` and CL1I020's phrase LOV both filter on `'04'`. A transition diagram would be a diagram of something that does not happen (OQ-E13 / OQ-F8).
3. **`CL_CANCEL_PROJ.CANCEL_STATUS` is write-once.** It is set on insert and never updated (`InsertClCancelProj:3866-3875` vs `UpdateProjCancelDoc:3838`). It is a classification attribute, not a state. **No diagram.**
4. **`CL_PROJECT.GO_LIVE_FLAG` is a milestone marker with a contested history**, not a transition system: no CL file sets it outside CL1I020's single save, the read side maps everything unknown to `00`, and the schema comment records a redefinition. Represent it as a **code table with a dual-meaning warning**, not a diagram.
5. **`CL_ALERT_MESSAGE` has no status column at all** — its lifecycle is `START_DATE`/`STOP_DATE` (`notes/05` §4.5).
6. **`PM_MAPPING_BANK.STATUS` (0/1/2) is a genuine state column but it is PM's table.** CL1I051 is its maintenance screen, so the code table belongs in the CL doc (§4.2) with an ownership note; the *state* belongs to PM's model.

### 5.2 The one diagram — `CL_state_stock_status`, with actors

Drawing rules (agreed with `notes/06` §13 and `notes/07` §11):

- Label every node **code first**, schema-comment Thai underneath: `0 ว่าง` · `1 จอง/เช่า` · `2 ตัดสต๊อค` · `3 ซ่อมปรับปรุง`. CL5I040's wording (`ว่างพร้อมขาย` / `ไม่ว่าง` / `ว่างไม่พร้อมขาย`) goes in a **footnote**, never on a node.
- Annotate every transition with its actor and its guard.

| Transition | Actor(s) | Guard | Side effect |
|---|---|---|---|
| *(birth)* → 0/1/2/3 | **CL1I020** via SAP `getStatusHouse` | fail-open to `0` | row created |
| `0 → 1` | **CL5I030** (the only deliberate user transition) | `MAT_TYPE='ZREN'`, SAP stock check returns 0, สัญญาเช่าเหมา (`contract_no` 7-8 = `04`); the contract-status clause is a **tautology and therefore inert** | **SAP goods movement 344** |
| `1 → 0` | **CL5I030** | `MAT_TYPE='ZREN'`, SAP stock check returns **1** | **SAP goods movement 343** |
| `0 ↔ 2` | **refused on screen** — `ไม่จัดทำโปรแกรม  ไปเพิ่มงานในการตรวจสอบกับ SAP ก่อนการแก้ไขสถานะบ้าน` (`CL5I030Action.java:106-108`); `2` can never be the "from" status either (`:187-195`) | — | — |
| `→ 1` | **CT** (21 live call sites, `CTQueryUtils.updateStockItemByStatus:4820`), **RE** (5 sites via the same helper), **PC**, **OD**, **IN**, **DM**, batch **B-5** | none | — |
| `→ 2` | **CT** (`CT3I310Action:1358, 1360`), batch **B-1** (บันทึกขาย, `AbstractProcessHpSaleUtils:2427`), batch **B-10** (`ProcessTaBankUtils:217-218`) and **B-11** (`ProcessTaBankFor01Utils:314-315`) — both `STRING_NUMBER_2`, see §0.1 | none | — |
| `→ 0` | batch **B-2/B-3/B-4** (ยกเลิก), **B-6/B-7** (ปิดสัญญา), **B-8/B-9** (ปลดอายัด), **B-12** (via CT's helper); CT; PC | **only B-6** has one: `and CL_MATERIAL_NO not in (select material_number from ct_contract where cust_status_code = 'D08' …)` — the single guarded write in the whole set | — |
| *(intended `2 → 1` rollback, **does not work**)* | B-10's `returnStock` update is **commented out** (`ProcessTaBankUtils:1324`); B-11's runs but passes `contractId` as the material number (`ProcessTaBankFor01Utils:1722`) | — | SAP goods movement **is** cancelled either way → Oracle and SAP diverge. Draw this as a dashed "intended but broken" edge, labelled |
| `0 ↔ 3` | **not reachable from any CL screen**; performed by PC/batch and tracked in `CL_STOCK_ITEM_CHANGE` (its schema comment is the evidence) | — | — |
| *(orthogonal)* `DELETE_FLAG='Y'` | **CL5I040**, CL5I010 cascade step 2.25, SAP MM sync | only rows with no live contract (CL5I040) | **no writer of `STOCK_STATUS` checks this flag** — draw it as a separate lane, not a state |

Two annotations that must appear on the diagram itself, because they are the findings users need:

- **CL5I030 implements 2 of the 12 possible transitions**; all other movement of this column happens without a user asking for it.
- **A CL5I030 correction can be silently reversed by any of ten batch jobs**, and there is no schedule in the repository saying when (OQ-F1).

### 5.3 What step 10 §4 must say when there is no diagram

For every other CL table, step 10 §4 states plainly: *"ตารางหลักของโมดูล CL ไม่มีวงจรสถานะ (state) — ข้อมูลถูกสร้าง แก้ไข และลบเท่านั้น สถานะเดียวที่มีวงจรจริงคือ `CL_STOCK_ITEM.STOCK_STATUS` ซึ่งโมดูล CL เป็นเพียงหนึ่งในผู้เปลี่ยนสถานะ"* — followed by §4.2's code table. Do not manufacture a diagram for `PROJ_STATUS`.

---

## 6. Commented-out / disabled logic — consolidated, ordered by business impact

Identifiers are **kept from the notes that first recorded them** and are never renumbered: `N2-#` = `notes/02` §9 items 1–7 · `N3-#` = `notes/03` §9.2 items 1–11 · `C-#` = `notes/04` §5.3 · `D-#` = `notes/05` §9.3 · `E-#` = `notes/06` §11 · `F-6`/`F-7` = `notes/07` §9.

### 6.1 The four menu-commented screens — three different reasons

These lead the inventory because each is a different migration decision (§3.5 has the verdicts).

| Screen | Classification | The load-bearing fact |
|---|---|---|
| **CL0I030** รหัสอำเภอ | menu closed, **code and popup still live** | อำเภอ has **two independent masters**: `CL_LOCATION` (CL0I020; read by cl, common, ct, dm, np, pm, process, re) and `CL_AMPHUR` + `CL_PROVINCE` (CL0I030; `CL_PROVINCE` read by ct, pc, re). **Nothing synchronises them**, and 9 other-module screens still open CL0I030's add popup. → OQ-A2 |
| **CL1I030** แบบบ้าน/อาคาร | menu closed **because it was already broken** | all three branches of `CLCtrlBean.saveClModel:799-839` commented out → guaranteed NPE; `findByPrimaryClModel:780-797` always returns an empty bean; and the key it used was wrong in both arity and field (`notes/06` §2.4) |
| **CL1I040** ทำเล/ชั้น | **deliberately decommissioned in 2005** | `saveCLSubModel` was removed from the local interface (`CLCtrlLocal.java:97`) and the implementation left commented in place, closed by `//End CL1I040 24/06/2005`. The web-tier `null` assignment was *forced* by that removal |
| **CL1I060** สาขาธนาคาร | **code fully alive, table never existed** | `CL_BANK_BR` is absent from both dumps and from live `all_objects` for every owner. `bankBrLov` — the LOV everyone actually uses — reads `CL_BANK` (`sqlLov.xml:756-764`), whose PK is the composite `(BANK_CODE, BANK_BR_CODE)` |

### 6.2 Impact-ordered inventory

**Tier 1 — silently changes what the system does with real money or real inventory**

| # | What was disabled | Remark / date in code | Consequence |
|---|---|---|---|
| N3-5 | the `catch(CallSapException sx){}` body in CL1I020's save (`CL1I020_1Action.java:262-263`) | none | a project saves with **zero `CL_STOCK_ITEM` rows** when SAP is down, with no warning of any kind |
| C-1 / C-2 | `saveClBank` and `findByPrimaryClBank` (`CL1I050_1Action.java:145, 76, 220`) | none | the bank master **cannot be maintained by hand anywhere in the system**; the only path is a Refresh that wipes the table first |
| D-1 | `RECtrlLocal.updateAddressReCustBook` after a SAP customer create/update | `ตาม Update ข้อมุลลูกค้าในตาราง RE_CUST_BOOK / mod by wOr / 10/10/2006 / ไม่ Update แล้ว จึงเอาออก` | since **2006** the RE booking address is never re-synced from the contract |
| D-2 | the `CT_DUE_LOG` error row for a failed `BAPI_ZAR_I_001` **create** (`CTcallBapiZar.java:292, 298-309`) | none | a create failure leaves **no database trace** — the contract has no `CUST_CODE` while SAP may already hold the customer |
| D-4 | the `CT_DUE_LOG` error row for a failed `BAPI_GOODSMVT_CREATE` (`CL5I030Action.java:243-250`) | none | SAP posting failures on CL5I030 are log-only |
| E-6 | `setPermitNo` / `setPermitDate` on both branches of `cl1I020SaveTbClProject` | none | `CL_PROJECT.PERMIT_NO` / `PERMIT_DATE` are never written by the project screen |
| E-7 | `setUserId` / `setLastDate` in `saveClStockItemPC5I030:1773-1774` | none | PC's stock write leaves no audit trail |

**Tier 2 — changes a business rule users can feel**

| # | What was disabled | Remark / date | Consequence |
|---|---|---|---|
| C-5 | the per-หน่วยงาน predicate in the MAC uniqueness check (`CLQueryUtils.java:1241, 1249`) | none | one PC cannot be a counter at two หน่วยงาน, **and an unchanged CL2I010 row can never be re-saved** (§3.1) |
| D-3 | `deleteOldAlertMessage()` purge on save (`CL3I010_1Action.java:253-254`) | `user ให้ยกเลิกเมทรอด deleteOldAlertMessage แก้โดย apiwich.s 9/11/2560` | `CL_ALERT_MESSAGE` has grown unbounded since **2017-11-09**, and the maintenance list ignores dates so it shows the full history |
| N2-1 | the whole `fwDelete()` + `saveCLProvince` path on CL0I020 (`CL0I020Action.java:34-72`) | none | จังหวัด/อำเภอ can never be deleted, only flagged `LOC_STS='C'`; also proves the screen once maintained `CL_PROVINCE` |
| N2-2 | the one-row-at-a-time delete guard on CL0I050 | none | bulk delete of Business Unit is now possible |
| N3-4 | `fwDelete` incl. `deleteClBusinessPlace` on CL1I010 (`CL1I010Action.java:37-60`) | none | ปุ่มลบ on รหัส สช. has no CL-side implementation |
| N3-6 | preserve-hand-edited-address block (`CL1I010_1Action.java:125-128, 170`) | none | a corrected `BP_ADDRESS` is overwritten by the recomposed string on every update |
| D-11 | CL1R010's แบบบ้าน + บ้านเลขที่ criteria and the เอื้ออาทร/เคหะชุมชน radios | none | the ตรวจนับสินค้า report cannot be narrowed below project level |
| D-12 | `validateForm()` required-field checks on CL1R010 / CL1R021 / CL1R022 | none | all three reports can be run with **no filter at all** |
| D-9 | CL3I010_2's ตกลง/close button (`CL3I010_2Frm.jsp:86-90`) | none | the broadcast popup can only be closed by the window chrome; the `onload` focus targets a button that no longer exists |
| D-10 | the `if(count > 0)` guard in `alertmessage.jsp:8, 28` | none | the popup opens once per session even with zero messages, and the COUNT query result is discarded |
| D-14 | CL3I010_2 auto-message U-4 (CT3I301 / FB60 notice) | none | one of four system notices is switched off |
| N3-7 | `setInterfaceStatus(PROJ_ID)` replaced by `PROJ_CODE` | `// แก้ issue 165 วันที่ 15/03/2553 Pat` | `INTERFACE_STATUS` now holds two different key spaces |
| N3-10 | `PERMIT_NO` / `PERMIT_DATE` handling in the Action and Prepare | none | pairs with E-6 — the fields are gone end to end |

**Tier 3 — dismantled screens (already covered in §6.1)**: N3-1, N3-2, N3-3 (CL1I030/CL1I040), E-2, E-3, E-5, C-1, C-2.

**Tier 4 — cosmetic, superseded or copy-paste**: N2-3, N2-4, N2-5, N2-6, N2-7, N3-8, N3-9, N3-11, C-3, C-4, C-6, C-7, C-8, C-9, C-10, C-11, C-12, D-5, D-6, D-7, D-8, D-13, D-15, D-16, E-1, E-4, E-8, E-9, E-10, E-11, E-12, E-13, E-14.

### 6.3 Dead code that is a landmine, not merely dead

Three items are unreachable **today** but would be destructive if re-wired during migration. They belong in step 10 §7 with a warning box, not in a "dead code" list.

| # | Code | Why it is dangerous |
|---|---|---|
| **F-7** | `PCCtrlBean.querySAP5I020ClStockItem:4385` — zero callers | contains `delete from CL_STOCK_ITEM where PROJ_ID = ?` followed by a re-`create` loop; one call would physically wipe a project's whole stock |
| **F-6** | `CTQueryUtils1.deleteOldAlertMessage:9175` — its only caller was commented out in 2017 | re-enabling it while porting **CT** would silently purge `CL_ALERT_MESSAGE` older than 7 days, reversing a documented user decision |
| **E-8** | `CLCtrlBean.saveStockStatusCT5I010:2119` — zero callers, and its `setRollbackOnly()` + `RowWasUpdatedException` are commented out (`:2149-2150`) | if re-wired it would overwrite concurrent edits with no optimistic-lock check |

Add the two live-but-unguarded siblings already in the risk section for context: `CLCtrlBean.deleteClStockItem:1787`'s fan-out bug (one existing row authorises deleting the whole batch, `notes/06` §5 #18) and `cl1I050SaveClBank`'s unqualified `DELETE FROM Cl_BANK`.

---

## 7. Open Questions — consolidated and triaged

65 questions were raised across steps 2–7: 7 in group A (`notes/02` §9, referenced here as **OQ-A1…A7** in that order), 12 in group B (`notes/03` §9.3 → **OQ-B1…B12**), OQ-C1…C10, OQ-D1…D14, OQ-E1…E13, OQ-F1…F9. IDs are preserved; nothing is renumbered.

The plan says step 8 keeps **genuine user decisions only**. The triage below routes the rest rather than dropping it.

### 7.1 The twelve that decide the migration

Ranked by how much the answer changes the work.

| Rank | ID(s) | Question | Why it is first-order |
|---|---|---|---|
| 1 | **OQ-A2** | อำเภอ has two masters (`CL_LOCATION` vs `CL_AMPHUR`+`CL_PROVINCE`). Which is authoritative, and should CL0I030's popup keep writing the legacy pair? | decides whether CL0I030 is migrated at all, and 9 other-module screens depend on the answer |
| 2 | **OQ-E1** | `STOCK_STATUS` wording: schema comment + CL5I030 (`1` จอง/เช่า, `3` ซ่อมปรับปรุง) vs CL5I040 (`1` ไม่ว่าง, `3` ว่างไม่พร้อมขาย). Which vocabulary goes on screen, and does `ว่างไม่พร้อมขาย` mean something operationally different? | this is the label set on the one state diagram the module has |
| 3 | **OQ-F1** | Where is the batch schedule? 47 of 49 auto classes have `main()`; the repository has no scheduler config of any kind | without it, CL5I030 corrections have no safe window and the class → `PROCESS_NAME` map cannot be completed |
| 4 | **OQ-D10 + OQ-D11 + (new) OQ-G1** | CL4I010: the `เงื่อนไขเพิ่มเติม(sql)` box is concatenated into the query that decides which contracts get posted to SAP, and there is **no role check on any CL screen** (§3.2). Who may use these screens, and what replaces the free-text SQL? | decides whether CL4I010 is migrated as-is, replaced by fixed filters, or retired |
| 5 | **OQ-D8 + OQ-D9** | `test_ออก_Microsoft_Word` and `testBapi` post to SAP from the production menu with no guards. Who can reach them, which SAP client, keep or delete? | 17 unguarded SAP write paths; a straight yes/no with a large scope impact |
| 6 | **OQ-B2** | CL1I020's delete physically removes `CL_MODEL` + `CL_SUB_MODEL` + `CL_STOCK_ITEM` + `CL_PROJECT` with only RE/CT as a guard. Intended, or should the rewrite refuse / soft-delete? | the module's most destructive single click |
| 7 | **OQ-E2 + OQ-C1** | CL1I050's Refresh empties `CL_BANK` before reloading. Keep wipe-and-reload, or move to upsert + `DELETE_FLAG`? Is `CL_BANK_BAK` the manual undo? | an empty SAP payload silently empties the bank master and reports success |
| 8 | **OQ-E13 + OQ-F8** | `PROJ_STATUS` has 8 codes, one setter (`'02'`, in module RD), yet `buView.jsp` and CL1I020's phrase LOV filter on `'04'`. Who moves a project to เปิดให้ทำสัญญา today? | *(these two are the same question — merged)*; decides whether `PROJ_STATUS` is modelled at all |
| 9 | **OQ-F6** | No batch writer checks `DELETE_FLAG`, so a unit cancelled on CL5I040 can be given a live `STOCK_STATUS` again. Defect or intended? | decides whether the new CL5I040 must be a hard state or stay a flag |
| 10 | **OQ-B4 + OQ-E8** | CL5I010/CL5I020 run a 25-statement cross-module re-key with **no rollback**. What is the agreed recovery, and are there already half-completed cascades in production? | needs a reconciliation query **before** migration |
| 11 | **OQ-C5 + OQ-C6** | CL1I051: ธนาคาร / สาขา / หน่วยงานขอเปิดบัญชี / วงเงินสดย่อย cannot be changed after creation (the UI validates them and the UPDATE ignores them), and every save demands a re-attached PDF | either a long-standing usability defect or a deliberate rule; the answer changes the new screen's whole edit mode |
| 12 | **OQ-D6** | The four `CL1R*` reports have no SQL in the repository. Which tables and filters do the `.rpt` files actually use? | the RE1R150/160 precedent: a dropped filter table made migrated reports come back empty |

### 7.2 Full triage

| Bucket | IDs | Where it goes |
|---|---|---|
| **User / business decision** (module doc §8 + user doc §4) | OQ-A2, A3, A4, A5, A6 · OQ-B2, B3, B6, B7, B8, B9, B11 · OQ-C3, C5, C6, C7, C9 · OQ-D2, D7, D8, D9, D10, D11, D12 · OQ-E1, E2, E6, E10, E11, E12, E13 · OQ-F2, F3, F4, F6 · **OQ-G1** (new, §3.2) | step 10 §8 and step 11 §4 |
| **Live-DB verification** (run with `nha-dbq.sh`, results into step 11 §4.1) | OQ-A7 · OQ-B1, B10, B12 · OQ-C4, C7, C10 · OQ-D1, D3, D4, D13, D14 · OQ-E3, E8, E9 · OQ-F5, F7, F8 | the verify pack — queries already drafted in `notes/06` §13 and `notes/07` §11 |
| **Migration-scope / IT decision** (not a user question) | OQ-A1 *(the `ThI002` collision — fix, do not reproduce)* · OQ-B4, B5 · OQ-C1, C2, C8 · OQ-D5, **D6** *(needs report-server access — not a user decision and not a DB query)*, D14 · OQ-E4, E5, E7 · OQ-F1, F9 | step 10 §8, flagged as "ทีม IT" |

Routing rules for the table above: the three buckets **partition** the 65 ids — each appears exactly once, except **OQ-C7** (`PURPOSE_TYPE='88'`) and **OQ-D14** (CL5I040's connection leak), which are deliberately double-routed because each needs a live-DB reading *before* the business/IT decision can be made. OQ-A1 sits only in the migration bucket: the `ThI002` message collision is a defect to fix, not a choice to offer.

### 7.3 Merges applied

| Merged | Reason |
|---|---|
| OQ-E13 ⟷ OQ-F8 | the same `PROJ_STATUS` question, reached from two directions (no setter / a dashboard that filters on `'04'`) |
| OQ-A2 ⟷ §6.1 CL0I030 | the dual-master finding and the menu-commented classification are one decision |
| OQ-B4 ⟷ OQ-E8 | "what is the recovery" and "has it already happened" are two halves of the CL5I010/CL5I020 cascade question |
| OQ-C1 ⟷ OQ-E2 | both ask what should happen when the `CL_BANK` reload fails or arrives short |
| OQ-D8 ⟷ OQ-D9 | one decision about the `test*` SAP-posting pages |

### 7.4 One new question raised by this step

**OQ-G1 — Who is allowed to use which CL screen?** No CL Action checks a role, an owning หน่วยงาน, or a project scope (§3.2); authorisation exists only as framework `FWStandard` rows that are not in the repository. Four screens are system-wide levers reachable by anyone with the menu entry: CL1I080 (moves the SAP posting date for 165 call sites), CL1I050 (can empty the bank master), CL4I010 (can repost any contract to SAP), and the two `test*` pages (post to SAP directly). The new system needs an explicit permission model for these; the old one cannot be read from source.

---

## 8. Carry-forward

### 8.1 To step 9 — the diagram set is now fixed

| Diagram | Content | Source |
|---|---|---|
| `CL_module_overview` | the five stages of §1.1 as bands; CL in the middle with CT/PM/PC/RE/DM/OD/IN/RD/batch/SAP around it; **show `CL_AUTO_PROCESS_LOG` gating the batch chain** — the one place CL controls another subsystem's execution | §1.1, `notes/07` §1.3 |
| `CL_activity_diagram` | swimlanes ผู้ดูแลระบบ / เจ้าหน้าที่ สช. / ระบบ FE / SAP / Batch, following §1.2's record flow; the CL3I010 broadcast is drawn **inside** this diagram, not as its own flow | §1.2 |
| `CL_flow_project` | CL1I020 save: dropdowns → duplicate check → SAP YMM008 → per-material YMM002 → 4-table write, **with the empty-catch branch drawn explicitly** as "SAP ล่ม → บันทึกสำเร็จ แต่ไม่มีข้อมูลบ้าน" | `notes/03` §0.5, §2.2 |
| `CL_flow_stock` | CL5I030 + CL5I040 + the batch writers, showing the Oracle-write-then-SAP-post ordering and the point where a failure leaves the two out of step | `notes/05` §2, §3 |
| `CL_flow_bank_payment` | CL1I050 Refresh (SAP → wipe → reload) → CL1I051 (`PM_MAPPING_BANK` S/H pair + `CL_ACCOUNT`) → CL2I010 → PM รับชำระ, with the blocking message | `notes/04` |
| `CL_flow_custcode` | CL4I010's per-contract loop: 5 look-ups → `BAPI_ZAR_I_001/002/003` → `CT_CONTRACT.CUST_CODE`, with the collect-and-continue error branch vs the abort-the-run branch | `notes/05` §1 |
| **`CL_state_stock_status`** | **YES** — per §5.2, code-first nodes, actor on every transition, `DELETE_FLAG` as a separate lane | §5.2 |
| `CL_er_diagram` | per `notes/06` §13: three real FKs solid, everything else application-enforced; add the CL-prefixed-but-not-CL-owned tables (§3.1 of `notes/07`) in a separate visual group | `notes/06` §13 |
| `CL_cross_module` | per `notes/07` §11: five edge types matching §2.2 above; `CL_STOCK_ITEM` as the hub with 8 inbound writer arrows | §2.2 |
| `CL_case1..N` | one per step-11 scenario (§8.3) | §8.3 |

**No `CL_state_proj_status` and no `CL_state_cancel_status`** — §5.1 items 2 and 3.

### 8.2 To step 10

- §1 ภาพรวมโมดูล: §2.1 volume paragraph, §2.2 mechanism table, §2.3 impact list, **§2.4 Prerequisites verbatim**, and `notes/07` §7 as the per-module matrix.
- §3 กลุ่มงานหลัก: use §1.1's five stages as the sub-headings, diagram-first.
- §4: **§4.2 status table + §4.3 anti-rows + §5.3's explicit "no module-wide state" statement**, then the `CL_state_stock_status` diagram.
- §7 Logic ที่ถูกปิด: §6.2 in tier order, with §6.1 leading and §6.3 as a warn box.
- §8 Open Questions: §7.1 as the headline list, §7.2's user-decision bucket in full.
- Appendix A: group by §1.1 stage; carry the three titles for CL5I030, the copy-pasted menu label for `test_ออก_Microsoft_Word`, and the bounded-depth caveat on testBapi verbatim (`notes/05` §9.5).

### 8.3 To step 11 — scenario candidates

Eight scenarios, covering every stage and every headline risk. The batch-overwrite one is **mandatory** per the plan.

| # | Scenario | Screens | Verbatim messages it must show | Diagram |
|---|---|---|---|---|
| 1 | เปิดโครงการใหม่และดึงข้อมูลบ้านจาก SAP — **รวมกรณี SAP ล่ม แล้วระบบบอกว่าบันทึกสำเร็จโดยไม่มีบ้านสักหลัง** | CL1I020 (+_1_1, _1_2) | `รหัสโครงการนี้มีอยู่แล้ว`, `กรุณาระบุรหัสโครงการ`, `กรุณาบันทึกข้อมูลโครงการก่อน` | `CL_flow_project` / `CL_case1` |
| 2 | **แก้สถานะบ้านแล้ว batch เปลี่ยนกลับเอง** — the most likely "ระบบเปลี่ยนข้อมูลเอง" complaint | CL5I030 + batch B-1…B-12 | `ไม่จัดทำโปรแกรม  ไปเพิ่มงานในการตรวจสอบกับ SAP ก่อนการแก้ไขสถานะบ้าน`, `ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากบ้านไม่ว่าง`, `ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากมีสัญญาในระบบ` | `CL_flow_stock` / `CL_case2` |
| 3 | ปรับลดหน่วย/ยกเลิก Stock และผลต่อรายงาน | CL5I040 + CL1I022 + CL1R022 | `ไม่พบข้อมูลที่ต้องการค้นหา เนื่องจากยังมีสัญญาที่ Active อยู่ หรือบ้านนี้เป็นปิดสัญญาโอนกรรมสิทธิ์ไปแล้ว`, `ยังไม่ได้เลือกรายการ` | `CL_case3` |
| 4 | **เครื่องรับชำระใช้งานไม่ได้เพราะยังไม่ลงทะเบียนช่องรับชำระ** | CL2I010 → PM2I010 | `ไม่สามารถใช้งานโปรแกรมรับชำระ เนื่องจากยังไม่กำหนดช่องรับชำระ ถ้ามีข้อสงสัย กรุณาติดต่อผู้ดูแลระบบงาน`, `มีข้อมูล Mac Address นี้อยู่แล้ว` | `CL_flow_bank_payment` / `CL_case4` |
| 5 | ดึงข้อมูลธนาคารจาก SAP แล้วรายการธนาคารหาย | CL1I050 → CL1I051 | `ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว` *(typo verbatim — shown even when the table was emptied)* | `CL_case5` |
| 6 | เปิดบัญชีธนาคารใหม่ และการแก้ไขที่ระบบไม่บันทึกให้ | CL1I051 | `กรุณา Upload File ก่อนบันทึกข้อมูล`, `กรุณาลบไฟล์เดิมก่อน แนบได้ครั้งละ 1 ไฟล์เท่านั้น `, `กรุณาระบุวงเงินสดย่อย` | `CL_case6` |
| 7 | สร้างรหัสลูกค้าในสัญญาเป็นชุด และเมื่อ SAP ปฏิเสธบางสัญญา | CL4I010 | `กรุณาใส่รหัสผู้สร้างข้อมูล`, `มีข้อมูลสัญญาทั้งหมด :N สัญญา`, `ไม่พบข้อมูล กรุณาตรวจสอบข้อมูลอีกครั้ง`, `ไม่พบ ContractNo ของสัญญา =…` | `CL_flow_custcode` / `CL_case7` |
| 8 | ประกาศแจ้งเตือนผู้ใช้ทั้งระบบ และทำไมบางคนไม่เห็น | CL3I010 (+_1, _2) | `ข้อความยาวเกินไป …ไม่เกิน 4000 ตัวอักษร…`, `กรุณาระบุข้อมูลให้ครบถ้วน`, `ลบข้อมูลเรียบร้อยแล้ว` | `CL_case8` |

Checklist themes for §3 (numbered 3.x, stable): status vocabulary (3.1, from OQ-E1) · อำเภอ master (3.2, OQ-A2) · project delete rule (3.3, OQ-B2) · bank reload rule (3.4, OQ-E2) · who may use CL4I010 / the `test*` pages (3.5, OQ-G1 + OQ-D8/D9) · batch window for stock corrections (3.6, OQ-F1) · CL1I051 edit rules (3.7, OQ-C5/C6) · report content (3.8, OQ-D6).

### 8.4 Verify-pack additions from this step

The pack drafted in `notes/06` §13 and `notes/07` §11 stands. Add one query, because §5.1's decision rests on it:

```sql
-- §5.1 item 2 / OQ-E13 + OQ-F8: does PROJ_STATUS move at all?
select proj_status, count(*) from cl_project group by proj_status order by 1;
-- §4.2: are GO_LIVE_FLAG values inside the documented set?
select nvl(go_live_flag,'(null)') f, count(*) from cl_project group by go_live_flag order by 2 desc;
-- §4.2 / OQ-B8: which CANCEL_STATUS values are actually in use?
select cancel_status, count(*) from cl_cancel_proj group by cancel_status;
```
