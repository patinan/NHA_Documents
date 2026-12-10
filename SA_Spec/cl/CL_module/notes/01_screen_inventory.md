# CL Module — Step 1: Screen Inventory & Wiring

Sources (all under REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`):
- Menu authority: `nhaWEB/WebContent/WEB-INF/xml/cl_menu.xml` (deployed, 4,999 bytes, 2025-04-17)
- Wiring: `nhaWEB/WebContent/WEB-INF/struts-config-cl.xml` (97 action paths) + `struts-config-ct-fe5.xml` (CL5 screens) + `struts-config-bapi.xml` (testBapi)
- `web.xml` loads 25 struts-config files; `struts-config-cl.xml`, `-ct-fe5.xml`, `-bapi.xml` are all loaded. (`struts-config-lookup.xml`, `-sec.xml` exist but are NOT loaded — irrelevant to CL.)
- Code: `nhaWEB/src/nha/cl/action/` 104 Action classes + `action/query/utils/CLQueryUtils.java` (4,372 lines) = 105 java files. `nhaWEB/src/nha/cl/bean/` contains no .java (only .svn).
- JSPs: `nhaWEB/WebContent/nha/cl/` 119 files (55 main + frm partials).

## 1. Live screen inventory (from deployed cl_menu.xml, in menu order)

Menu tree: root `ข้อมูลพื้นฐาน (Control)` → node0 `ข้อมูลพื้นฐาน` (single node, all 27 entries flat).

All 27 rows below have status = **live**. Other statuses are in section 2 (menu-commented) and section 3 (orphan/stale). No screen has status = prototype.

| # | ref_id | Menu Thai title (verbatim) | Action class | struts-config | JSP | Angular migrated |
|---|--------|---------------------------|--------------|---------------|-----|------------------|
| 1 | CL0I010 | ที่อยู่ กคช. | CL0I010Action / _1Action | cl | CL0I010.jsp | yes |
| 2 | CL0I020 | ข้อมูลสถานที่ (จังหวัด, อำเภอ) | CL0I020Action / _1Action | cl | CL0I020.jsp | yes |
| 3 | CL0I040 | คำนำหน้าชื่อ | CL0I040Action / _1Action | cl | CL0I040.jsp | yes |
| 4 | CL0I050 | ข้อมูล Business Unit | CL0I050Action / _1Action | cl | CL0I050.jsp | yes |
| 5 | CL1I010 | ข้อมูลรหัส สช. | CL1I010Action / _1Action | cl | CL1I010.jsp | yes |
| 6 | CL1I020 | ข้อมูลโครงการ | CL1I020Action / _1 / _1_1 / _1_2 | cl | CL1I020.jsp | yes |
| 7 | CL1I050 | ข้อมูลธนาคาร | CL1I050Action / _1Action | cl | CL1I050.jsp | yes |
| 8 | CL1I051 | ข้อมูลบัญชีธนาคาร การเคหะ | CL1I051Action / _1Action | cl | CL1I051.jsp | yes |
| 9 | CL1R051 | รายงานบัญชีธนาคาร การเคหะ | PrepareCL1R051Action | cl | CL1R051.jsp | yes |
| 10 | CL1I070 | ข้อมูลวันหยุด | CL1I070Action / _1Action | cl | CL1I070.jsp | yes |
| 11 | CL1I080 | กำหนดค่าเริ่มต้นระบบ | CL1I080Action / _1Action | cl | CL1I080.jsp | yes |
| 12 | CL1I090 | ข้อมูลหน่วยงาน | CL1I090Action / _1Action | cl | CL1I090.jsp | yes |
| 13 | CL2I010 | กำหนดช่องรับชำระที่ counter | CL2I010Action / _1 / _2 | cl | CL2I010.jsp | yes |
| 14 | CL3I010 | แจ้งเตือนผู้ใช้ | CL3I010Action / _1 / _2 | cl | CL3I010.jsp | yes |
| 15 | CL4I010 | สร้างรหัสลูกค้าในสัญญา | CL4I010Action | cl | CL4I010.jsp | yes |
| 16 | testLOV | ทดสอบ LOV ตัวใหม่ | TestLOVAction / PrepareTestLOVAction | cl | TestLOV.jsp | yes (TestLOV) |
| 17 | Bapi | ทดสอบข้อมูล | (nha/testBapi/*) | bapi | (nha/testBapi/Bapi.jsp) | — |
| 18 | test_ออก_Microsoft_Word | ทดสอบ LOV ตัวใหม่ *(label wrong — page outputs MS Word)* | TestWordAction | cl | TestWord.jsp | yes (TestWord) |
| 19 | CL5I010 | แก้ไขแบบบ้าน | CL5I010Action | **ct-fe5** | CL5I010.jsp | yes |
| 20 | CL5I020 | แก้ไขทำเล ชั้น | CL5I020Action | **ct-fe5** | CL5I020.jsp | yes |
| 21 | CL5I030 | แก้ไขสถานะบ้าน(เช่าเหมา) | CL5I030Action | **ct-fe5** | CL5I030.jsp | yes |
| 22 | CL5I040 | ปรับลดหน่วย (ยกเลิก Stock) | CL5I040Action | **ct-fe5** | CL5I040.jsp | yes |
| 23 | CL1R010 | รายงานการตรวจนับสินค้าประจำปี | PrepareCL1R010Action | cl | CL1R010.jsp | yes |
| 24 | CL1I021 | บันทึกข้อมูลโครงการรับผิดชอบ ภายในหน่วยงานฝ่าย บข. | CL1I021Action / _1Action | cl | CL1I021.jsp | yes |
| 25 | CL1R021 | รายงานข้อมูลโครงการรับผิดชอบ ภายในหน่วยงานฝ่าย บข. | PrepareCL1R021Action | cl | CL1R021.jsp | yes |
| 26 | CL1I022 | บันทึกข้อมูลโครงการยกเลิก/ปรับลดหน่วย | CL1I022Action / _1Action | cl | CL1I022.jsp | yes (+CL1I022_1) |
| 27 | CL1R022 | รายงานข้อมูลโครงการยกเลิก/ปรับลดหน่วย | PrepareCL1R022Action | cl | CL1R022.jsp | yes |

Notes:
- Entries 19-22 (CL5I0x0) are wired in **struts-config-ct-fe5.xml**, not the CL config → they were added as part of a later "FE5" change package owned by CT. Their Actions still live in `nha/cl/action/`.
- Entry 17 `Bapi` links to `nha/testBapi/Bapi.do` (struts-config-bapi.xml, 142 bapi paths) — code is outside `nha/cl`.
- Entry 18's `<value>` is a copy-paste of testLOV's label; the `<name>` (`test_ออก_Microsoft_Word`) is what identifies the page.
- Sub-screens (`_1`, `_1_1`, `_1_2`, `_2`) are detail/popup pages opened from their parent, correctly absent from the menu.

## 2. Menu-commented screens (Action + JSP + struts mapping still present)

Four `<!--attribute>` blocks at the end of the deployed menu:

| ref_id | Commented menu title | Still mapped? | Still reachable? | Assessment |
|--------|---------------------|---------------|------------------|------------|
| CL0I030 | รหัสอำเภอ | yes (`/nha/cl/CL0I030`, `_1`, prepare*) | **YES — used as popup by other modules** | LIVE, not dead. `openDGDialog('nha/cl/prepareCL0I030_1.do?mode=add', 700, 300, '')` is called from RE1I020/030/050/060/070/080/090 frm.jsp, IN1I040frm.jsp, PC5I040frm.jsp (x2). Menu entry removed so users cannot maintain อำเภอ standalone, but the add-อำเภอ popup is still embedded in 9 other-module screens. → Open Question + Commented-out inventory. |
| CL1I030 | แบบบ้าน/อาคาร | yes | direct URL only | Referenced ONLY by struts-config-cl.xml + both cl_menu copies. Likely superseded by CL5I010 แก้ไขแบบบ้าน. |
| CL1I040 | ทำเล/ชั้น | yes | direct URL only | Same; likely superseded by CL5I020 แก้ไขทำเล ชั้น. (`PrepareCL0I020_1_1Action.java:61,63` still sets `CL1I040_lovMap` — copy-paste leftover, CL0I020_1_1 was cloned from CL1I040.) |
| CL1I060 | สาขาธนาคาร | yes | direct URL only | Bank-branch maintenance disabled; branch data presumably now maintained elsewhere or frozen. |

Full accounting of the 34 files matching `CL0I030` (so the "9 popup callers" claim is closed):
4 = CL0I030's own JSPs, 4 = its own Action classes, 2 = the two cl_menu copies, 1 = struts-config-cl.xml,
9 = the popup callers listed above (RE x7, IN1I040, PC5I040), 6 = log-string artifacts (see CAUTION),
plus 2 leftovers:
- `nhaWEB/WebContent/errorAlert.jsp:23,25` — developer scratch link (`<a href='/nha/cl/CL0I030.jsp?programID=CL0I030'>dfdf</a>`), one line already commented out. Noise.
- `nhaWEB/WebContent/nha/cl/TestWord.jsp:7,10` — **real quirk, not noise**: TestWord declares `String programID = "CL0I030";` and `standardName = "CL0I030Standard"`, so the MS-Word test page registers itself with the framework under CL0I030's program id and therefore inherits CL0I030's `FWStandard` permission/config row. Verify the consequence in Step 5.

**CAUTION for later steps:** several other-module Action classes contain the literal strings `CL0I030Action` / `CL0I030_1Action` in **log messages only** (CT3I050Action:258,267, CT3I051Action:253,262, CT3I110Action:83, CT5I020Action:100, IN1I040_1Action:82, RE1I030Action:244-commented). These are copy-paste artifacts from cloning CL0I030Action as a template — **not** real calls. Do not count them as cross-module usage.

## 3. Stale / orphan artifacts (exclude from the module doc, list in Appendix A as noise)

| Artifact | Finding |
|----------|---------|
| `nhaWEB/src/cl_menu.xml` | **STALE dev copy.** Only 12 entries, old titles (CL0I050 = "รหัส User", CL0I020 = "จังหวัด", CL1I020 = "รหัสโครงการ"), all four now-commented screens still active, and no CL1I051/CL1I08x/CL1I09x/CL2/CL3/CL4/CL5/CL1R*. Confirms the rule: deployed `WEB-INF/xml/cl_menu.xml` is the authority. |
| `nha/cl/PC5I040.jsp` | Stray duplicate. Its `body-canvas` points at `/nha/pc/PC5I040frm.jsp`; the real PC5I040 has Actions in `nha/pc/action/` and is mapped in `struts-config-pc-a02.xml`. No `/nha/cl/PC5I040` mapping exists. Not a CL screen. |
| `TestBookMark.jsp` + `TestBookMarkfrm.jsp` + `TestBookMarkAction.java` (1,128 lines) + `PrepareTestBookMarkAction.java` | **Unmapped orphan with real code.** No `path=` in ANY struts-config, not in the menu. The frm imports CT beans (CT3I060Bean, CT3I050CtHeirBean, CTCustomer2Bean, CT3I060CtTermOfPaymentBean) and embeds the `AppsupportXVB.cab` ActiveX object → it was a CT-contract Word/bookmark output prototype. NOT the ancestor of the Angular `TestScanner` page (that one is a new document-scanner test, `menuName = 'TEST_SCANNER - ทดสอบ Scan เอกสาร'`). |
| `PrepareCL0I020_1_1Action.java` | **Unmapped orphan class.** No `path="/nha/cl/prepareCL0I020_1_1"` (or `CL0I020_1_1`) in any struts-config, and no `CL0I020_1_1*.jsp` exists — only CL1I020 has real `_1_1`/`_1_2` sub-screens. The class logs `"message prepareCL1I040Action"` and sets session key `CL1I040_lovMap` (lines 61, 63) → it was cloned from the CL1I040 LOV prepare. Dead code. Confirm in Step 2 while reading CL0I020 that nothing forwards to it. |
| `CL0I050_1frm_bk.jsp` | Backup file (`_bk`). Its body still alerts `'รหัสคำนำหน้าซ้ำ'` (a CL0I040 message) → CL0I050_1 was cloned from CL0I040_1. Not reachable. |

Dead-prototype 5-point signature: **no CL screen matches it.** Every unmapped JSP above still has a real Action class or is a duplicate of a live screen elsewhere, so CL has zero dead prototypes (unlike DM).

## 4. JSP vs mapping diff (mechanical)

55 main (non-`frm`) JSPs. Unmapped: `PC5I040`, `TestBookMark`, `TestWord`.
`TestWord.jsp` is a false positive — it is the `<forward name="success">` target of `path="/nha/cl/testWord"` (lowercase `t`), so it is reachable. Real orphans = `PC5I040`, `TestBookMark` only.

## 5. Title disagreements: deployed menu vs existing per-screen SA docs

25 per-screen SA docs exist under `Spec/SA/cl/`. Menu wins; record these as Open Questions (do not silently pick one).

| ref_id | Deployed menu | Existing per-screen SA doc title |
|--------|---------------|----------------------------------|
| CL0I010 | ที่อยู่ กคช. | ข้อมูล กคช. |
| CL0I020 | ข้อมูลสถานที่ (จังหวัด, อำเภอ) | ข้อมูลพื้นที่ (จังหวัด/อำเภอ) |
| CL0I050 | ข้อมูล Business Unit | ข้อมูล สช. (แท่ง / Business Area) |
| CL1I010 | ข้อมูลรหัส สช. | ข้อมูลหน่วยงานการเคหะ (สช.) |
| CL1I021 | บันทึกข้อมูลโครงการรับผิดชอบ ภายในหน่วยงานฝ่าย บข. | กำหนดหน่วยงานรับผิดชอบการขาย/ยื่นสินเชื่อของโครงการ |
| CL5I030 | แก้ไขสถานะบ้าน(เช่าเหมา) | แก้ไขลักษณะบ้าน |

**CL0I050 vs CL1I010 possible swap:** the docs call CL0I050 "สช./Business Area" and CL1I010 "หน่วยงานการเคหะ (สช.)", while the menu calls CL0I050 "Business Unit" and CL1I010 "รหัส สช.". Resolve in Step 2/3 by reading the actual JSP field labels + target tables (`CL_BUSINESS_AREA` vs `CL_BUSINESS_PLACE`), then report.

Screens with NO per-screen SA doc (must be covered from source in Steps 3-5): `CL1R010`, `CL1R021`, `CL1R022`, `CL1R051`, `testLOV`, `test_ออก_Microsoft_Word`, `Bapi`(testBapi).
Sub-screens with no own doc (covered under parent): `CL1I020_1/_1_1/_1_2`, `CL2I010_1/_2`, `CL3I010_1/_2`, and all `*_1` detail pages except `CL1I022_1`.

## 6. Counts for Appendix A

- Live menu entries: **27** (24 CL screens + testLOV + testBapi + test_ออก_Microsoft_Word)
- Of which reports: 4 (CL1R010, CL1R021, CL1R022, CL1R051)
- Menu-commented but still wired: 4 (CL0I030 live-as-popup, CL1I030, CL1I040, CL1I060)
- Orphan artifacts: 2 (PC5I040.jsp stray, TestBookMark unmapped) + 1 backup JSP
- Angular migration coverage: all 27 live entries except `Bapi` have a page under `src/app/pages/cl/`; plus an extra new page `TestScanner` with no legacy counterpart.
