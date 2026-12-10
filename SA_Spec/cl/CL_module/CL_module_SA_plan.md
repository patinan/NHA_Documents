# CL Module SA Spec — Incremental Build Plan

Target deliverables = full output set of skill `/nha-sa-module-doc CL`.
Execute one step per session. Tick the box when the step's output file exists and meets done-criteria.

## Fixed context (do not re-derive)

- REF = `/mnt/d/workspace/SourceCode/DmEX/workspace` (NOT the `../../../` path in CLAUDE.md)
- Read legacy JSP/Java/XML with `iconv -f windows-874 -t utf-8`; always `grep -a` (TIS-620 files read as binary)
- Screen authority = `REF/nhaWEB/WebContent/WEB-INF/xml/cl_menu.xml` (deployed), NOT struts-config, NOT `nhaWEB/src/dm_menu.xml`
- Schema: `../nha-backend/db/existing_schema.sql` for columns; PK/FK/index ONLY in `existing_schema.sql.bak-2026-06-22` (current dump is constraint-stripped)
- Live DB queries: `nha-dbq.sh` (read-only Oracle runner)
- SVG render check: Playwright from `e2e/` + Windows Thai fonts (no `qlmanage` on WSL)
- HTML skeleton: copy head+cover from `Spec/SA/od/OD_module/OD_module_SA.html`, Thai `<h2>` numbering — NOT `nha-sa-doc/references/html-template.md`
- Notes + generator script live in `Spec/SA/cl/CL_module/notes/` (survives sessions; scratchpad does not)
- Existing per-screen SA docs `Spec/SA/cl/<REF_ID>/` = cross-check only, never the source of truth

## Module facts already established

- 27 live menu entries + 4 entries commented OUT in the menu but whose Action classes still exist: CL0I030 (รหัสอำเภอ), CL1I030 (แบบบ้าน/อาคาร), CL1I040 (ทำเล/ชั้น), CL1I060 (สาขาธนาคาร) → Commented-out inventory + Open Question
- `test*` screens (`testLOV`, `test_ออก_Microsoft_Word`, `Bapi`/testBapi) are LIVE CL production pages; testBapi code sits under `nha/testBapi/`, not `nha/cl/`
- Code size: 105 Java files / ~19k LOC under `nha/cl`, `CLQueryUtils.java` = 4,372 lines, 119 JSPs
- CL is a master-data/control module: it is consumed by every module AND writes outward (CL4I010 → CT_CONTRACT, CL5I030/CL5I040 → CL_STOCK_ITEM status that RE/CT booking depends on). Cross-module section is this doc's center of gravity.
- Batch classes touching CL tables (start list): ProcessCancelAidandBuying, ProcessCancelDueTaBank, ProcessCancelDMUtils, ProcessCloseContractUtils, ProcessCloseSequester(+Utils), ProcessTaBankUtils, ProcessTaBankFor01Utils, CancelDMConstants

---

## Steps

- [x] **1. Screen inventory & wiring** (DONE) → `notes/01_screen_inventory.md`
  Parse deployed `cl_menu.xml` (name/value/link triples) → live list. Diff vs `struts-config-cl.xml` mappings and vs the 119 JSPs. Apply the 5-point dead-prototype signature to every JSP with no mapping. Resolve oddballs: `PC5I040.jsp` sitting in the cl JSP dir, `TestBookMark` vs migrated `TestScanner`, `CL0I050_1frm_bk.jsp`. Note which of the 25 existing per-screen SA docs disagree with the menu title.
  Done: table of ref_id | menu Thai title | Action class | struts-config | JSP | Angular-migrated, with live / menu-commented / orphan classified into sections.

- [x] **2. Screen group A — ข้อมูลพื้นฐานทั่วไป** → `notes/02_group_a_basic.md`
  CL0I010 ที่อยู่ กคช. · CL0I020 ข้อมูลสถานที่ · CL0I030 รหัสอำเภอ (menu-commented) · CL0I040 คำนำหน้าชื่อ · CL0I050 Business Unit · CL1I080 กำหนดค่าเริ่มต้นระบบ · CL1I090 ข้อมูลหน่วยงาน · CL1I070 ข้อมูลวันหยุด.
  Per screen: verbatim Thai title, actions, flow, validations with exact Thai messages, tables + key columns, status columns set/checked, cross-screen record flow, COMMENTED_OUT_LOGIC (what it did, verbatim remark/date/author, file:line, business consequence).

- [x] **3. Screen group B — โครงการ & สินค้าคงเหลือ** (DONE) → `notes/03_group_b_project_stock.md`
  CL1I010 รหัส สช. · CL1I020 ข้อมูลโครงการ (+CL1I020_1, _1_1, _1_2) · CL1I021 โครงการรับผิดชอบ ฝ่าย บข. · CL1I022 โครงการยกเลิก/ปรับลดหน่วย (+CL1I022_1) · CL1I030 แบบบ้าน/อาคาร (menu-commented) · CL1I040 ทำเล/ชั้น (menu-commented) · CL5I010 แก้ไขแบบบ้าน · CL5I020 แก้ไขทำเล ชั้น. Same per-screen contract as step 2.

- [x] **4. Screen group C — ธนาคาร & ช่องทางรับชำระ** (DONE) → `notes/04_group_c_bank_payment.md`
  CL1I050 ข้อมูลธนาคาร · CL1I051 ข้อมูลบัญชีธนาคาร การเคหะ (+_1) · CL1I060 สาขาธนาคาร (menu-commented, +_1) · CL2I010 กำหนดช่องรับชำระที่ counter (+_1, _2). Same per-screen contract.

- [x] **5. Screen group D — งานกระทบข้อมูลจริง, รายงาน, test screens** (DONE) → `notes/05_group_d_ops_reports.md`
  CL3I010 แจ้งเตือนผู้ใช้ (+_1, _2) · CL4I010 สร้างรหัสลูกค้าในสัญญา (SAP/BAPI path — trace fully) · CL5I030 แก้ไขสถานะบ้าน (เช่าเหมา) · CL5I040 ปรับลดหน่วย (ยกเลิก Stock) · reports CL1R010 / CL1R021 / CL1R022 / CL1R051 · testLOV · test_ออก_Microsoft_Word · testBapi (`nha/testBapi/`).
  Extra for CL4I010/CL5I030/CL5I040: exactly which columns in which OTHER module's tables get written, and the guard conditions.
  **Result headline for steps 8/10**: group D holds the module's four unguarded write paths — CL4I010's free-text SQL feeding a SAP posting loop, `test_ออก_Microsoft_Word` (posts a hardcoded committed goods movement and runs บันทึกขาย on any contract id — it produces NO Word document), testBapi (15 of 34 pages post to SAP, verified live), and CL5I030/CL5I040's unauditable `CL_STOCK_ITEM` updates. `testLOV` is the only inert `test*` screen.

- [x] **6. Data model pass** (DONE) → `notes/06_data_model.md`
  Single full pass over `CLQueryUtils.java` (4,372 lines): every table (what it stores, keys, operations), distinct join pairs, hardcoded status/type code values + meanings, status-like columns split by who SETS vs who CHECKS, LOV tables, commented-out SQL. Cross-check every table against `existing_schema.sql`; PK/FK from the `.bak-2026-06-22` dump. Tables in query but not in schema → mark "not in schema (trust query)".
  **Also cover the WRITE path — there are FIVE of them, not one** (four established in step 3, a fifth in step 4): (a) EJB entity beans via `CLCtrlLocal.save*`/`delete*`; (b) EJB session methods doing plain JDBC (`CLCtrlBean.updateSaleAgencyClProject:2188`); (c) **static JDBC straight from the web tier, no EJB** (`CLQueryUtils.saveClCancelBean:3621`, `processUpdateModelHouse:2391`, `processUpdateSubModelHouse:2819`); (d) `new CLCtrlBean()` instantiated as a POJO in the web tier for `genSequence`, bypassing the container (`CL1I020_1Action.java:192`); (e) **web-tier JDBC wrapped in a real JTA `UserTransaction` with `rollback()`** — the only correct one in the module (`CLQueryUtils.saveMappingBankBean:4174-4253`, CL1I051). For path (a) the code lives in `nhaEJB` (there is no `session` package under `nhaWEB/src/nha/cl`). For every `save*`/`delete*` method used by a CL screen, confirm the target table and what the saveFlag actually does. **saveFlag is not a single I/U/D set**: group B adds server-side `E` (= update-with-lock, `CL1I020_1Action.java:203`) and a client-side grid machine `I`/`E`/`Q`/`D` (`CL1I020_1_1Action.java:66-93`). Confirm in particular whether `D` is a physical `DELETE FROM` or a soft flag — the Step 2 claim "CL0I030 is the only real physical delete" is already **false**: `CLCtrlBean.cl1I020DeleteTbClProject:1694-1738` physically removes CL_MODEL + CL_SUB_MODEL + CL_STOCK_ITEM + CL_PROJECT.
  Also resolve, because step 3 §5 depends on it: the primary keys declared by the entity beans `nha.cl.entity.ClModel*` / `ClSubModel*` / `ClProject*` / `ClStockItem*`, and whether `CLCtrlBean.saveClModel`'s (commented-out) WHERE clause would have keyed on MODEL_CODE alone across all projects.
  Known cross-module tables already seen in CLQueryUtils: CT_CONTRACT(25), CL_STOCK_ITEM(18), CL_BUSINESS_PLACE(10), PM_MAPPING_BANK, PM_COST_CTR, PC_*, RE_CUST_BOOK, RE_BLOCK_LIST, DM_TR_RFG*, FW_ORGANIZATION.
  **Step 5 additions**: the "CL0I030 is the only physical delete" claim is now false a **third** time — `CLCtrlBean.saveAlertMessage:2049` calls `local.remove()` on `CL_ALERT_MESSAGE`. `CLCtrlBean.java:2018` is the **only** `setRollbackOnly()` in CL (exception to the step-4 §0.2 finding). New tables to cover: `CL_ALERT_MESSAGE`, `CT_DUE_LOG`, `CT_LEASE_ITEM`, `CT_CONTRACT_TYPE1`, `CT_DOC_TRANSFER`, `CT_STATUS`, `CUST_STATUS`, `CL_TITLE`, and the views `V_CL_PROJECT`, `V_CL_PROJ_TYPE`, `V_CONTRACT_LEASE`.

  **Result headline for steps 7/8/10**: the write paths are **seven**, not five — add (f) `CLCtrlBean.forExecuteUpdate:1088` / `selectString:1110`, arbitrary caller-supplied SQL that **every module** routes through CL's session bean via `CtrlUtils.java:328,342`; and (g) web-tier `setAutoCommit(false)` with **no `rollback()` anywhere** (`CLQueryUtils.processUpdateModelHouse:2400`, `processUpdateSubModelHouse:2828`). Physical deletes: **21 sites**, incl. an unqualified `DELETE FROM Cl_BANK` (`CLCtrlBean:917`) and a fan-out bug in `deleteClStockItem:1787` (one existing row authorises deleting the whole batch). `setRollbackOnly()` appears **16 times**, not once — the step-5 addition below is wrong on that point. `CL_STOCK_ITEM.STOCK_STATUS` code `3` is decoded two different ways in the same file (`ซ่อมปรับปรุง` vs `ว่างไม่พร้อมขาย`) → step 8 must draw the state model with code-first labels. Entity beans `ClBankBr`/`ClEmp`/`ClProjectItem` point at tables that **do not exist in the database** (live-checked) → CL1I060 is unmigratable, not merely menu-commented; CL1I030/CL1I040 are dead at the persistence layer too (`saveClModel:799` NPEs, `saveCLSubModel` call sites commented out). The `.bak-2026-06-22` dump **does** declare PKs/FKs on CL tables (column-level, on a continuation line) and they agree with the entity beans; the four keyless tables are `CL_BUSINESS_PLACE`, `CL_LOCATION`, `CL_AMPHUR`, `CL_PROVINCE`. Status set-vs-check table is in §7.2: the schema comment settles `STOCK_STATUS 3 = ซ่อมปรับปรุง` (CL5I040's wording is the outlier); `CL_PROJECT.PROJ_STATUS` has 8 codes but **one** setter, hardcoded `'02'`, called from module **RD** — no CL screen sets it; `INTERFACE_STATUS` is not a status but the old-system project code; `GO_LIVE_FLAG` carries two documented meanings. `CT_DUE_LOG` is covered in §1.3 (written from CL4I010's BAPI error path, not from any CL query class).

- [x] **7. Batch jobs + cross-module evidence** (DONE) → `notes/07_batch_crossmodule.md`
  (a) grep `nha/process/` (+ nhaEJB) for every CL table → which batch changes CL data, with actor "Batch"; missing OS schedule = Open Question.
  (b) Which other modules' Actions/QueryUtils READ or WRITE CL tables (table-ownership sweep). **The earlier note "no other module imports CLQueryUtils directly — verified" is FALSE** (step 4): `ODQueryUtils.java:2105` calls `CLQueryUtils.cl1I050QueryClBank`. **Sweep DONE in step 6 §8.1** — call sites by package: cl 75, ct 8, ajx 5, pm 5, od 1, process 1, servlet 1; the CT sites (`CT3I310Action.java:513,624,767,860,1007,1105,1358,1360`) WRITE `CL_STOCK_ITEM.STOCK_STATUS` through CL's own utility. Also step 6 §10: seven `CLCtrlBean` methods exist only to serve PC/RE/DM/RD/bapiUtil. Step 7 still owes the reverse direction (other modules' SQL hitting CL tables without going through CL code) and the full `nha/process/` sweep. Known outbound edges to record: CL1I051 → `PM_MAPPING_BANK`/`CL_ACCOUNT` → PM bill/daily-payin/BNK_CONFIG + OD; CL2I010 → `CL_COUNTER_PAYMENT_CHANNEL` → 10 PM cashier screens (`PM2I010Action.java:1137-1138` blocks the whole รับชำระ program when the row is missing).
  (c) Which CL writes land in other modules' tables/status columns.
  (d) Master data CL consumes from other modules (FW_*, PM_*).
  **Step 5 additions** (see `notes/05_group_d_ops_reports.md` §9.5): outbound — CL4I010 → `CT_CONTRACT.CUST_CODE` + SAP customer master; CL5I030 → `CL_STOCK_ITEM.STOCK_STATUS` + SAP goods movement 343/344; CL5I040 → `CL_STOCK_ITEM.DELETE_FLAG`; CL3I010 → every logged-in user of every module. Inbound — CL3I010_2's popup reads ~27 CT/PM tables and views. **CL does not own `CL_STOCK_ITEM.STOCK_STATUS`**: CT (4 sites), OD (1), PC (2) and six batch classes write it too, so batch can overwrite a CL5I030 correction.
  All with file:line. Produce the per-module inbound/outbound matrix + "what breaks if CL changes" note.

  **Result headline for steps 8/9/10/11.** CL's own code is **5.6%** of all 3,673 CL-table references (cl 207 vs ct 1,429, re 465, pm 329, dm 266, pc 231, batch 215) and **120 of 288 system-wide LOVs** in `sqlLov.xml` read a CL table. Batch writes exactly two CL tables: **`CL_AUTO_PROCESS_LOG`** — a batch-owned CL table no CL screen touches, whose `process_name='autoFine'` row **gates six บอกเลิก/เพิกถอน jobs** (`ProcessCancelDMUtils.isAutoFineRunning:6739`), so truncating it stops them silently — and `CL_STOCK_ITEM.STOCK_STATUS`, written from **ten** batch classes (not six), of which only `ProcessCloseContractUtils:611` has any guard and **none honours `DELETE_FLAG`**. There is **no schedule anywhere in the repo** (47/49 auto classes have `main()`, zero Quartz/timer/.bat/.sh/crontab) → OQ-F1. Reverse sweep: **`CL_ACCOUNT` is PM-owned** (`PMCtrlBean.deleteAllClAccount:6039` = unqualified `DELETE FROM cl_account`, from PM0I010); `CL_STOCK_CHG`/`CL_UR_RMK`/`CL_REASON_RMK` are PC-owned; `CL_OLD_*` PM/batch-owned; `CL_STOCK_CANCEL`/`CL_MAPPING_LAND`/`CL_ZONE`/`CL_FORM_PETITION` CT-owned; **39 CL-prefixed tables have zero references in the whole application** (OQ-F3). `CL_RUNNING` also generates **`CT_CONTRACT.CONTRACT_NO`** (`AbstractDCSSessionBean.getNextRunningNo:267`, base class of all 13 session beans) — correcting step 6 OQ-E5. CL's alert purge lives in **CT** (`CTQueryUtils1.deleteOldAlertMessage:9175`) and is now unreachable. PM's รับชำระ resolves its counter channel through **CL's arbitrary-SQL gateway** (`PM2I010Action.java:1130` → `CtrlUtils.selectString` → `CLCtrlBean.selectString:1110`), so path (f) is load-bearing, not just an exposure. No module other than CL writes `CL_PROJECT`/`CL_MODEL`/`CL_SUB_MODEL`/`CL_BUSINESS_PLACE`/`CL_LOCATION`/`CL_TITLE`/`CL_BANK`/`CL_HOLIDAY`/`CL_CANCEL_PROJ*` — every apparent hit was a CL table inside a subquery of a write to a non-CL table.

- [x] **8. Synthesis + state-model decision** (DONE) → `notes/08_synthesis.md`
  End-to-end picture per business stage; cross-module map; condition/comparison matrix (per screen: who may edit, project gate, SAP interaction, tables written, downstream effect); status code table (code, meaning-from-code, who sets it, dual meanings, batch-only codes).
  DECISION, do not force: CL is master data — a module-wide state model may not exist. Candidates are CL_STOCK_ITEM status (CL5I030/CL5I040) and CL_CANCEL_PROJ. Record the decision + reason; if no real status column, state that explicitly in the doc instead of inventing a diagram.
  Also assemble: commented-out logic inventory ordered by business impact (4 menu-commented screens go here), and Open Questions (genuine user decisions only).
  **Step 7 additions** (`notes/07_batch_crossmodule.md` §11): the `CL_STOCK_ITEM.STOCK_STATUS` actor list is now complete — CL5I030 (only deliberate user transition), CT (24 call sites via `CTQueryUtils.updateStockItemByStatus:4820` + 3 own statements), PC, RE (5), OD, IN, DM, batch (10 classes) — annotate every transition with its actor and note that only one writer has a guard and none honours `DELETE_FLAG`. Add to the condition matrix a "who else writes this table" column (`CL_STOCK_ITEM`, `CL_ACCOUNT` = another module, silently). New dead-code entries: F-6 `CTQueryUtils1.deleteOldAlertMessage:9175` (unreachable since 2017), F-7 `PCCtrlBean.querySAP5I020ClStockItem:4385` (zero callers; contains `delete from CL_STOCK_ITEM where PROJ_ID = ?`). "No module-wide state model" is reinforced: outside `CL_STOCK_ITEM` no CL table has a lifecycle, and `PROJ_STATUS` is set only from RD.

  **DECISION recorded (`notes/08_synthesis.md` §5) — do not re-litigate.** CL has **no module-wide state model**; step 10 §4 must say so in Thai instead of drawing one. **Exactly one state diagram is justified — `CL_STOCK_ITEM.STOCK_STATUS`** — drawn code-first with the schema-comment Thai, CL5I040's wording in a footnote, and the **actor named on every transition** (CL5I030 implements 2 of 12 possible transitions; the other 20 writers move it without a user asking). Rejected with reasons: `PROJ_STATUS` (8 codes, 1 setter, hardcoded `'02'`, in module **RD**), `CANCEL_STATUS` (write-once — set on insert, `UpdateProjCancelDoc:3838` never touches it), `GO_LIVE_FLAG` (milestone marker with a documented redefinition → code table + warning), `CL_ALERT_MESSAGE` (lifecycle is START_DATE/STOP_DATE), `PM_MAPPING_BANK.STATUS` (real state column, but PM's table — include the code table with an ownership note, not the state).
  **Second decision — authorisation (§3.2).** **No CL Action performs a role, ownership or project-scope check anywhere**; access control is entirely the framework `FWStandard`/programID layer, which is not in the repository. The only user-derived scoping in the module is CL1I022's `BP_START` auto-fill and CL3I010_2's `bpCode` branching. Four screens are system-wide levers reachable by anyone with the menu entry: CL1I080, CL1I050, CL4I010, and the two `test*` SAP pages → **new question OQ-G1**.
  **Correction F-8 to step 7 §1.4** (`notes/08` §0.1, both call sites re-opened): batch writers **B-10 `ProcessTaBankUtils:217` and B-11 `ProcessTaBankFor01Utils:314` set `STOCK_STATUS = '2'`, not `'0'`** — they are `→ 2` actors, so the step-9 state diagram must not group them with the ยกเลิก/ปิดสัญญา writers. Worse, **neither can undo its own stock cut**: `ProcessTaBankUtils:1324`'s `returnStock` update is commented out, and `ProcessTaBankFor01Utils:1722` passes `contractId` where the method expects `materialNo` (this confirms OQ-F7). Both still cancel the SAP goods movement, so Oracle and SAP diverge — draw it as a dashed "intended but broken" edge and add it to step 10's risk section.
  Also produced: the five-stage business grouping (§1.1) that steps 10 §3 and Appendix A must use; the record-flow narrative (§1.2); a **Prerequisites table with verbatim failure messages** (§2.4) for step 10 §1 and step 11 §1; the full condition matrix incl. the "who else writes this table" column (§3.1); the consolidated status/code table (§4.2) plus the anti-rows `INTERFACE_STATUS`, `RENT_FLAG`, `saveFlag`, `flagSaveTable` (§4.3); the commented-out inventory in four impact tiers with **original IDs preserved** (`N2-#`/`N3-#`/`C-#`/`D-#`/`E-#`/`F-#`, §6.2) plus a three-item **landmine** list (§6.3: F-7, F-6, E-8); and the triage of all **65** Open Questions into user decisions / live-DB checks / migration-scope calls, with five merges applied (§7).

- [x] **9. Diagrams** (DONE) → `notes/gen_diagrams.py` + `*.svg` + `*.drawio` in `CL_module/`
  ONE generator script using `.claude/skills/nha-sa-module-doc/references/diagram_generator.py`. Set: `CL_module_overview`, `CL_activity_diagram`, `CL_flow_<area>` (2–4), `CL_state_<column>` (only if step 8 says yes), `CL_er_diagram`, `CL_cross_module`, `CL_case1..N` (one per user-doc scenario).
  Render every SVG to PNG with Playwright from `e2e/` and LOOK at each one; fix arrowheads on borders, edges through boxes, overlapping parallel segments, clipped labels, wrong swimlane for the triggering actor. Unique arrow-marker id per diagram. Iterate until clean.
  **Step 8 additions — the set is fixed, see `notes/08_synthesis.md` §8.1 for the per-diagram content spec.** Ten diagrams + the case diagrams: `CL_module_overview` (five stages; must show `CL_AUTO_PROCESS_LOG` gating the batch chain) · `CL_activity_diagram` (swimlanes ผู้ดูแลระบบ / เจ้าหน้าที่ สช. / ระบบ FE / SAP / Batch; the CL3I010 broadcast goes **inside** this one) · `CL_flow_project` (must draw the empty-`catch(CallSapException)` branch explicitly) · `CL_flow_stock` · `CL_flow_bank_payment` · `CL_flow_custcode` · **`CL_state_stock_status` — YES**, code-first nodes, actor on every transition, `DELETE_FLAG` as a separate lane · `CL_er_diagram` · `CL_cross_module` (five visually distinct edge types matching §2.2; `CL_STOCK_ITEM` as the hub with 8 inbound writer arrows) · `CL_case1..8`. **Do NOT draw `CL_state_proj_status` or `CL_state_cancel_status`** — §5.1 rejects both with reasons.

  **Result — 17 diagrams written, all checked visually.** Generator = `notes/gen_diagrams.py` (self-contained copy of
  `diagram_generator.py`, extended with per-edge colour/width/dash, multi-line edge labels, a `note`/`lane` node kind,
  Thai-aware label-width estimation, per-edge anchor offsets `exit_off`/`entry_off`, and a self-check that re-parses every
  `.svg` / `.drawio` **and** the SVG `content` attribute as XML right after writing). Re-render with
  `node Spec/SA/cl/CL_module/notes/render_check.js <outDir> [name …]` (Playwright required by absolute path from `e2e/node_modules`,
  so it runs from any cwd) — every PNG was inspected and the routing/label defects it exposed were fixed.
  Files in `CL_module/` (`.svg` + `.drawio` each), with the canvas size steps 10/11 must budget for:
  `CL_module_overview` 1700x1010 · `CL_activity_diagram` 1700x1080 · `CL_flow_project` 1420x1250 · `CL_flow_stock` 1640x1200 ·
  `CL_flow_bank_payment` 1660x1010 · `CL_flow_custcode` 1560x1120 · `CL_state_stock_status` 1660x950 · `CL_er_diagram` 1700x1030 ·
  `CL_cross_module` 1700x1010 · `CL_case1` 1460x470 · `CL_case2` 1460x700 · `CL_case3` 1460x470 · `CL_case4` 1460x440 ·
  `CL_case5` 1460x430 · `CL_case6` 1460x470 · `CL_case7` 1460x470 · `CL_case8` 1460x450.
  Marker ids are `arrow<Name>_<hex colour>` — unique across all 17 files, so every diagram can be inlined into the same HTML page.
  Edge colours carry meaning and are documented **inside** the diagrams (legend boxes in `CL_cross_module`, `CL_state_stock_status`
  and the footer of `CL_activity_diagram`): green = ผู้ใช้สั่งเอง · น้ำเงิน = โปรแกรม/โมดูลอื่น · ส้ม = batch · ม่วง = SAP · แดง = เส้นทางที่ทำให้ข้อมูลเพี้ยน.
  Steps 10/11 must keep those legends when inlining, and re-run the generator + `render_check.js` before rebuilding either HTML.

- [x] **10. Technical HTML** (DONE) → `CL_module/CL_module_SA.html`
  Head+cover copied from `Spec/SA/od/OD_module/OD_module_SA.html`. Sections: 0 Document Info · สารบัญ · 1 ภาพรวมโมดูล (overview diagram + Cross-Module sub-heading with `CL_cross_module` + per-module inbound/outbound/evidence table + upstream-downstream impact note + Prerequisites master-data table with real error messages) · 2 Activity Diagram · 3 กลุ่มงานหลัก (diagram-first per area) · 4 สถานะ/ตารางเปรียบเทียบเงื่อนไข (or the explicit "no module-wide state" statement) · 5 ฐานข้อมูล (ER + core/audit tables + missing-from-schema warn box) · 6 Batch Job/ระบบภายนอก · 7 Logic ที่ถูกปิด · 8 Open Questions · Appendix A screen inventory grouped by stage, prototypes flagged · Appendix B source traceability.
  Build via a script that substitutes `{{SVG_*}}` placeholders so diagrams can be re-inlined after step 9 reruns.
  **Step 8 additions — section-by-section source map is in `notes/08_synthesis.md` §8.2.** §1 takes §2.1 (volume paragraph), §2.2 (five coupling mechanisms), §2.3 (impact top-5) and **§2.4 Prerequisites verbatim**; §3 uses §1.1's five stages as the sub-headings (ตั้งค่าระบบ / เปิดโครงการ+stock / ธนาคาร+รับชำระ / งานที่กระทบข้อมูลจริง / รายงาน); §4 takes §4.2 + §4.3 and must open with §5.3's explicit Thai "ไม่มีวงจรสถานะ" statement before the one state diagram; §5 adds `notes/07` §3.1 (CL-prefixed but not CL-owned) and §3.2 (39 orphans); §7 takes §6.2 in tier order with §6.1 leading and **§6.3 as a warn box** (F-7's `delete from CL_STOCK_ITEM where PROJ_ID = ?` with zero callers, F-6's alert purge that must not be re-enabled while porting CT, E-8); §8 takes §7.1 (the twelve) + §7.2's user-decision bucket. Appendix A groups by the §1.1 stage and carries §3.5's four menu-commented verdicts (CL0I030 = **migrate**, CL1I030/CL1I040/CL1I060 = **drop**).

  **Result — `CL_module_SA.html` written, 590 KB, 12 `<h2>`, 34 tables, 9 inlined SVGs.**
  Built from `notes/CL_module_SA_template.html` by `notes/build_sa_html.py` (substitutes `{{SVG_<name>}}` with the
  contents of `CL_module/<name>.svg`; the script also fails the build on a leftover placeholder or a duplicate marker id).
  Rebuild after any step-9 rerun with `python3 Spec/SA/cl/CL_module/notes/build_sa_html.py` — the same script takes
  `user` as its argument for step 11 (`CL_module_SA_user_template.html` → `CL_module_SA_user.html`).
  `gen_diagrams.py` was re-run first: all 34 `.svg`/`.drawio` files came back **byte-identical**, so step 9's visual pass stands.
  Head+cover copied from `OD_module_SA.html` with its duplicated `<style>` tag fixed. Cover date 22/08/2026.
  Only the **9 non-case** diagrams are inlined here (`CL_case1..8` belong to step 11's user doc).
  Section map as planned, plus two additions that were needed and are not in `notes/08` §8.2:
  **§3.6** (the three `test*` screens as their own sub-heading — `notes/05` §9.5 forbids collapsing them into one row) and
  **§5.3** (the seven write paths + the 21-site physical-delete census + the rollback discipline, from `notes/06` §3/§5/§6).
  §4 opens with §5.3's verbatim "ไม่มีวงจรสถานะ" statement; no `PROJ_STATUS`/`CANCEL_STATUS` diagram was drawn.
  Step-12 checks already pass **on this file**: `grep -c "{{SVG"` = 0 · all 9 SVGs and all 9 `content=` mxfile attributes
  parse as XML · marker ids unique within the page · div/table/tr/pre/p tags balanced · `body.scrollWidth` 1180 = no page-level h-scroll.
  Rendered and inspected in Chromium (cover, §1, §2, §3, §4, §5, §6, §7) — Thai renders, diagrams inline, wide tables scroll inside `.scroll-x`.

- [x] **11. User HTML** (DONE) → `CL_module/CL_module_SA_user.html`
  Same CSS skeleton, business language only (screen code + Thai name OK; no table/BAPI names). Fixed 4 sections: `1. ภาพรวม` (activity diagram + cross-module in business words + prerequisites: what to prepare / where / exact message when missing) · `2. เหตุการณ์จริงหน้างาน` 6–9 scenarios, each = who/does-what step table + red box of verbatim system messages + its `CL_case<N>` diagram + policy-change warn boxes · `3. ตารางยืนยันความเข้าใจ` numbered 3.x, referenced from scenario text, answer cell with blank lines · `4. สิ่งที่ขอจากทีม IT` including `4.1 ผลตรวจข้อมูลจริง (ทำเสร็จแล้ว)` — run the row-count-per-status verify pack with `nha-dbq.sh` and put the RESULTS in the doc.
  Also dump **CL_MESSAGE** (`msg_code`, `msg_desc`) with `nha-dbq.sh` — `NhaAction.handleException` resolves error codes from that table, not from `error.properties`, so the Thai text of codes 00001/00009/00010/00013 exists nowhere in the repo.
  Group C additions to the verify pack (step 4): dump `PM_PURPOSE_ACC_OPEN` (purpose codes, incl. whether `88` exists); `COUNT(*)` on `CL_BANK` and on `CL_BANK` where `DELETE_FLAG` is not null; `COUNT(*)` on `CL_BANK_BR` (decides whether CL1I060 is migrated or dropped); `CL_COUNTER_PAYMENT_CHANNEL` count per `BP_CODE`; `PM_MAPPING_BANK` count per `STATUS` x `DR_CR`.
    CL_STOCK_ITEM queries must guard duplicate natural keys (DELETE_FLAG='Y' twins): use a MAX() scalar subquery, never a bare PROJ_ID+MODEL_CODE+HOUSE_NO join.
  **Step 7 additions to the verify pack** — the runnable block is in `notes/07_batch_crossmodule.md` §11: `CL_AUTO_PROCESS_LOG` runs per `PROCESS_NAME` (answers OQ-F1 "which jobs actually run" without an OS schedule) and the `autoFine` gate rows per month; `CL_STOCK_ITEM` rows with `DELETE_FLAG='Y'` per `STOCK_STATUS` (OQ-F6); `PROJ_ID+HOUSE_NO` duplicates (OQ-F5); `CL_ACCOUNT` count (OQ-F2); row counts on the 39 orphan CL tables (OQ-F3); full `CL_RUNNING` dump (expect `CT_CONTRACT` rows); `CL_COUNTER_PAYMENT_CHANNEL` per `BP_CODE`. User-doc scenarios must include one where **batch overwrites a CL5I030 correction** — the most likely "the system changed my data by itself" complaint — and the PM prerequisite message verbatim: `ไม่สามารถใช้งานโปรแกรมรับชำระ เนื่องจากยังไม่กำหนดช่องรับชำระ ถ้ามีข้อสงสัย กรุณาติดต่อผู้ดูแลระบบงาน` (`PM2I010Action.java:1136-1137`).
  **Step 8 additions.** The **eight scenarios are chosen** — `notes/08_synthesis.md` §8.3 lists each with its screens, its verbatim message set and its `CL_case<N>` diagram: 1 เปิดโครงการ+ดึงบ้านจาก SAP (incl. the SAP-down silent-empty-stock case) · 2 **แก้สถานะบ้านแล้ว batch เปลี่ยนกลับเอง** (mandatory) · 3 ปรับลดหน่วย/ยกเลิก Stock → รายงาน · 4 เครื่องรับชำระใช้งานไม่ได้ · 5 ดึงข้อมูลธนาคารจาก SAP แล้วรายการหาย · 6 เปิดบัญชีธนาคาร + การแก้ไขที่ระบบไม่บันทึกให้ · 7 สร้างรหัสลูกค้าเป็นชุด + SAP ปฏิเสธบางสัญญา · 8 ประกาศแจ้งเตือนทั้งระบบ. §1's prerequisites come from §2.4 (ten rows, each with its exact message or its "no message at all" observable). §3's checklist themes are fixed at 3.1–3.8 (§8.3). Verify-pack additions from step 8 are in §8.4 (`PROJ_STATUS`, `GO_LIVE_FLAG`, `CANCEL_STATUS` distributions — they close the §5.1 state-model reasoning).

  **Result — `CL_module_SA_user.html` written, 261 KB, 4 `<h2>` sections + สารบัญ, 13 `<h3>`, 14 tables, 9 inlined SVGs**
  (`CL_activity_diagram` + `CL_case1..8`). Built from `notes/CL_module_SA_user_template.html` by
  `python3 Spec/SA/cl/CL_module/notes/build_sa_html.py user`. Head/CSS/cover copied from the **tech template**
  (`notes/CL_module_SA_template.html`, which already has the duplicated `<style>` tag of `OD_module_SA_user.html` fixed);
  cover date 22/08/2026. `gen_diagrams.py` was NOT re-run — nothing in step 9 changed.
  Sections as planned: §1 ภาพรวม (five-stage "ใครทำอะไร" table + no-permission-model warn box + activity diagram +
  cross-module in business words + the ten-row Prerequisites table from `notes/08` §2.4, rewritten without table names
  and with the live counts folded in) · §2 the **eight fixed scenarios of §8.3**, each = who/does-what step table +
  red box of verbatim messages + its `CL_case<N>` diagram + warn box cross-referencing "กรุณาตอบที่ข้อ 3.x" ·
  §3 checklist **3.1–3.13** (3.1–3.8 are §8.3's fixed themes; 3.9–3.13 added for scenario coverage —
  cancelled-units-still-written (OQ-F6), SAP-down silent save (N3-5), the alert popup (D-3/D-9/D-10),
  the `'A03 '` defect (OQ-D13), the counter-channel MAC re-save defect (C-5) — nothing renumbered) ·
  §4.1 **ผลตรวจข้อมูลจริง with real RESULTS** (25 numbered checks V1–V25 + a six-item headline box + the runnable SQL) ·
  §4.2 the eight things only IT can answer.

  **The verify pack was run for real on 2026-08-22** (`nha-dbq.sh`, read-only, live NHAFE schema) — raw output and
  reading are persisted in **`notes/11_verify_results.md`** (plan rule 4). It covers `notes/06` §13, `notes/07` §11,
  the step-4 and step-8 additions, and the live-DB bucket of §7.2. Headline findings now in the document:
  the six บอกเลิก/เพิกถอน jobs died Dec 2010–Jan 2011 while AutoDue / CT3P020 / AutoProcessCheckDebtAll / autoFine ran
  into Feb 2026 (OQ-F1/F4) · **167,544** cancelled units still carry a live `STOCK_STATUS`, 93,301 of them `0` (OQ-F6) ·
  `CT_STATUS_CODE` holds only `A03` length 3, so the `'A03 '` NOT IN never matches and **26,403** ติดตามหนี้ contracts'
  houses are offered as ว่าง (OQ-D13) · `PROJ_STATUS='04'` = **980 / 1,369** with no CL setter (OQ-E13/F8) ·
  `PURPOSE_TYPE='88'` does not exist (OQ-C7 = dead branch) · `CL_BANK` 11,241 vs `CL_BANK_BAK` 5,659 → the backup is a
  stale snapshot, not an undo (OQ-C1/E2) · **5,597** contracts point at a missing `CL_MODEL` row (OQ-B4/E8 — the
  half-completed cascade is real, 0.42 %) · `CL_BANK_BR` → **ORA-00942 / absent from `all_objects`**, CL1I060 = drop (OQ-C4) ·
  `CL_MESSAGE` dumped in full, 17 rows (OQ-B1) · 809 contracts without `CUST_CODE` = CL4I010's real backlog ·
  `CL_ALERT_MESSAGE` 127 rows, **all expired**, longest 3,809 chars, no inverted ranges (OQ-D2/D3) ·
  CL5I030's id-vs-code dropdown join **does** return rows (OQ-D1 closed).
  Five items could not be answered from the DB and are carried into §4.2 / the plan: OQ-C10, OQ-D14, OQ-D6, OQ-E3, OQ-A7.
  Step-12 checks already pass **on this file**: `grep -c "{{SVG"` = 0 · all 9 SVGs and all 9 `content=` mxfile attributes
  parse as XML · marker ids unique within the page · div/table/tr/pre/p/td/th/ul/ol/li tags balanced ·
  `body.scrollWidth` 1180 = no page-level h-scroll. Rendered and inspected in Chromium (cover, §1, §2, §3, §4):
  Thai renders, all 9 diagrams inline at 1052 px, wide tables scroll inside `.scroll-x`.
  One fix after the visual pass: `test_ออก_Microsoft_Word` inside `<code>` shaped badly in the monospace fallback —
  replaced with the plain Thai menu wording.
  Second pass fixed four label claims that the notes — not the counts — must decide: `PROJ_STATUS` `00`/`88`/`99`
  now carry §4.2's schema-comment names (Presale / Sunk Cost / ยกเลิก, **not** เริ่มต้น / ยกเลิก / ปิดโครงการ),
  `PM_MAPPING_BANK.STATUS` `2` = ยกเลิก, `DR_CR` S/H = บัญชีหลัก / House bank (not ด้านรับ/ด้านจ่าย), and
  `GO_LIVE_FLAG` letters got their §4.2 meanings. §3's 3.1 and 3.8 are now cross-referenced from §2 as the plan
  requires (scenario 2 and scenario 3) — all thirteen 3.x items are reachable from the scenario text.

- [x] **12. Close-out checks + summary** (DONE)
  `grep -c "{{SVG" ` both HTML files = 0 · marker ids unique within each file · every `.drawio` and `.svg` parses as XML · each SVG's `content` attribute re-parses as an mxfile (draw.io-editable).
  Print: files written, diagram list, scenario/checklist/open-question counts, top findings to confirm (the 4 menu-commented screens, any status dual meanings, batch-vs-screen contradictions).

  **Result — all checks PASS.** Runner is now durable: `python3 Spec/SA/cl/CL_module/notes/step12_checks.py`
  (exit 0 = pass); re-run it after any step-9/10/11 rerun.
  Checks executed on 2026-08-22, both HTML files: `{{SVG` placeholders **0** (and 0 leftover `{{...}}` of any kind) ·
  `id=` attributes unique within each file (tech 50 ids / 39 of them marker-arrow; user 36 / 32) ·
  all **34** `.drawio` + `.svg` files parse as XML · all **17** standalone SVGs carry a `content=` attribute that
  re-parses as an `mxfile` with an `mxGraphModel` (draw.io-editable) · the **9 + 9** inlined `<svg>` blocks parse and
  their `content=` re-parses too, and each one is **byte-identical to its standalone `.svg`** (exact substring compare,
  not whitespace-normalised) — so the two HTML files are in sync with the diagram set and no rebuild is outstanding.
  `step12_checks.py` deliberately checks **more** than the plan text asks: every `id=` attribute (not only marker ids),
  any leftover `{{...}}` placeholder (not only `{{SVG`), and the inlined-vs-standalone SVG sync.

  **Files written by this plan** (`Spec/SA/cl/CL_module/`): `CL_module_SA.html` 590 KB · `CL_module_SA_user.html` 263 KB ·
  17 `.svg` + 17 `.drawio` · `notes/01..08`, `notes/11_verify_results.md` · `notes/CL_module_SA_template.html`,
  `notes/CL_module_SA_user_template.html`, `notes/build_sa_html.py`, `notes/gen_diagrams.py`, `notes/render_check.js`,
  `notes/step12_checks.py`.

  **Diagram list (17).** Tech doc inlines 9: `CL_module_overview`, `CL_cross_module`, `CL_activity_diagram`,
  `CL_flow_project`, `CL_flow_bank_payment`, `CL_flow_stock`, `CL_flow_custcode`, `CL_state_stock_status`,
  `CL_er_diagram`. User doc inlines 9: `CL_activity_diagram` (shared) + `CL_case1..CL_case8`.

  **Counts.** Tech doc: 12 `<h2>`, 33 `<h3>`, 34 tables. User doc: 4 `<h2>` + สารบัญ, 13 `<h3>`, 14 tables,
  **8 scenarios**, checklist **3.1–3.13** (all thirteen present and cross-referenced from §2), **25 live-DB checks V1–V25**.
  **65 Open Questions**, none renumbered, split three ways in §8.2 (user/business · live-DB · migration-scope) with
  OQ-C7 and OQ-D14 deliberately in two buckets; **12** of them are the scope-deciding headline list in §8.1.

  **Top findings to confirm with the customer** (all already in the docs; repeated here as the close-out shortlist):
  1. The 4 menu-commented screens get **different verdicts**: CL0I030 (รหัสอำเภอ) = **migrate** — it is the popup 9 other
     screens depend on and its two-source master (`CL_LOCATION` vs `CL_AMPHUR`+`CL_PROVINCE`) is OQ-A2; CL1I030, CL1I040 =
     **drop** (dead at the persistence layer — `saveClModel:799` NPEs, `saveCLSubModel` call sites commented out);
     CL1I060 = **drop**, its table `CL_BANK_BR` returns ORA-00942 and is absent from `all_objects`.
  2. **Status dual meanings.** `CL_STOCK_ITEM.STOCK_STATUS` code `3` is decoded two ways in the same file
     (`ซ่อมปรับปรุง` per schema comment + CL5I030 vs `ว่างไม่พร้อมขาย` in CL5I040) — the diagram is code-first and
     CL5I040's wording is footnoted (OQ-E1). `GO_LIVE_FLAG` carries two documented meanings; `INTERFACE_STATUS` is not a
     status at all (old-system project code). `PROJ_STATUS` has 8 codes but a single hardcoded `'02'` setter living in
     module **RD** — 980 of 1,369 projects sit at `'04'` with no CL setter (OQ-E13/F8).
  3. **Batch contradicts the screens.** `CL_STOCK_ITEM.STOCK_STATUS` has 21 writers besides CL5I030; **10 batch classes**
     write it, only one has a guard and **none honours `DELETE_FLAG`** — 167,544 cancelled units still carry a live status
     (93,301 of them `0`), so a CL5I030 correction can be silently reverted overnight (user-doc scenario 2).
     `ProcessTaBankUtils:217` / `ProcessTaBankFor01Utils:314` set `'2'` and **cannot undo their own stock cut**
     (`returnStock` commented out; `contractId` passed where `materialNo` is expected) while still cancelling the SAP
     goods movement → Oracle and SAP diverge. There is **no schedule anywhere in the repo** (OQ-F1); the run log shows the
     six บอกเลิก/เพิกถอน jobs died Dec 2010–Jan 2011 while AutoDue/CT3P020/autoFine ran into Feb 2026.
  4. **Landmines before porting**: `PCCtrlBean.querySAP5I020ClStockItem:4385` (zero callers, contains
     `delete from CL_STOCK_ITEM where PROJ_ID = ?`) · `CTQueryUtils1.deleteOldAlertMessage:9175` (CL's alert purge, living
     in CT, unreachable since 2017 — must not be re-enabled while porting CT) · `CLCtrlBean:917` unqualified
     `DELETE FROM Cl_BANK` behind CL1I050's Refresh button.
  5. **Ownership / scope**: CL's own code is 5.6 % of all 3,673 CL-table references, 120 of 288 system-wide LOVs read a CL
     table, `CL_ACCOUNT` is PM-owned, 39 CL-prefixed tables have zero references anywhere (OQ-F3), and **no CL screen
     checks a role** (OQ-G1) although 4 system-wide levers are reachable from the menu.
  6. Still open after the live-DB pass, carried to §4.2: **OQ-C10, OQ-D14, OQ-D6, OQ-E3, OQ-A7**.

---

## Rules that apply to every step

1. Source = reference project only. Every statement cites `file:line`. Ambiguity → Open Questions, never invented.
2. Thai alert/error text copied verbatim from JSP/Action.
3. Commented-out business logic is a required deliverable at every screen step, not only step 8.
4. Write the step's notes file BEFORE ending the session (context compaction loses everything else).
5. Numbering in the user doc is stable — add h3 sub-headings, never renumber 3.x.
6. Re-running step 9 requires rebuilding BOTH HTML files (they inline the SVGs).
