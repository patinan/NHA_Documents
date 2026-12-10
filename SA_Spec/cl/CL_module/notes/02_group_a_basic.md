# CL Module — Step 2: Screen Group A (ข้อมูลพื้นฐานทั่วไป)

Screens: CL0I010, CL0I020, CL0I030 (menu-commented), CL0I040, CL0I050, CL1I070, CL1I080, CL1I090.
All paths relative to REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`, code under `nhaWEB/src/nha/cl/action/`, JSP under `nhaWEB/WebContent/nha/cl/`.

---

## 0. Shared framework facts (apply to every group-A screen)

**Two-screen CRUD pattern.** `prepare<ID>.do` → list screen `<ID>.jsp` (search + result table + ลบ) → `prepare<ID>_1.do?mode=add|update&row=n` opens the detail **popup** `<ID>_1.jsp` (เพิ่ม / ตกลง / ลบ / ยกเลิก). On success the popup returns to `/openerReloadAndClosePopup.jsp?programID=<ID>` which refreshes the list behind it. Data access: `CLQueryUtils.query*` for reads (plain JDBC), EJB `CtrlUtils.getCL()` → `CLCtrlLocal.save*` for writes, driven by `bean.setSaveFlag("I"|"U"|"D")`.

**Message catalogues (verbatim, the doc must quote these).**
`nhaWEB/src/resources/message.properties` (success/info, via `rb.getString`):
| code | text |
|---|---|
| 00001 | บันทึกข้อมูลเรียบร้อย |
| 00002 | ลบข้อมูลเรียบร้อย |
| 00003 | ปรับปรุงข้อมูลเรียบร้อย |
| 00004 | ข้อมูลมีอยู่แล้ว ไม่สามารถเพิ่มได้ |
| 00005 | ไม่พบข้อมูลสำหรับปรับปรุง |
| 00006 | ไม่สามารถจัดเก็บข้อมูลได้ เนื่องจากข้อมูลซ้ำ |
| 00007 | ไม่พบข้อมูล |
| 00015 | key มีการ update ไปก่อนหน้านี้แล้ว |

`nhaWEB/src/resources/error.properties` (via `Utility.setErrorPage`, `framework/utils/Utility.java:722-749`):
| code | text |
|---|---|
| 00001 | ไม่สามารถค้นหาข้อมูลได้ เนื่องจากฐานข้อมูลมีปัญหา |
| 00002 | ไม่สามารถลบข้อมูลได้ เนื่องจากฐานข้อมูลมีปัญหา |
| 00003 | ไม่สามารถเพิ่มข้อมูลได้ เนื่องจากฐานข้อมูลมีปัญหา |
| 00004 | ไม่สามารถปรับปรุงข้อมูลได้ เนื่องจากฐานข้อมูลมีปัญหา |
| 00005 | ไม่สามารถลบข้อมูลได้ เนื่องจากมีรายละเอียดปลีกย่อย |
| 00006 | ไม่สามารถจัดเก็บข้อมูลได้ เนื่องจากข้อมูลซ้ำ |
| 00007 | ไม่พบข้อมูล |

> **CORRECTION (added in Step 3): there is a THIRD catalogue, and it is not in the repo.**
> `NhaAction.handleException(..., errorCode, addmsg, ex)` (`nhaWEB/src/nha/util/action/NhaAction.java:61-82`) does **not** read `error.properties`. It calls `CLCtrlLocal.queryErrorMsg(errorCode)`, whose body is `SELECT msg_desc FROM cl_message WHERE msg_code = ?` (`nhaEJB/ejbModule/nha/cl/session/CLCtrlBean.java:1141-1160`), then shows the result via `alertMessage`. So `Utility.setErrorPage(request,"00001",...)` → `error.properties`, `rb.getString("00007")` → `message.properties`, and `handleException(...,"00009",...)` → the DB table **CL_MESSAGE**. Codes 00009 / 00010 / 00013 (used by group B) exist only there and must be dumped from the live DB.

**IMPORTANT — the same code number means different things in the two files** (e.g. 00003 = "ปรับปรุงข้อมูลเรียบร้อย" as a message but "ไม่สามารถเพิ่มข้อมูลได้..." as an error). The Actions mix both. Always state which bundle a code came from.

**Client-side JS constants** (`nhaWEB/WebContent/includes/main-js.js:10-27`):
ThW006 = `ข้อมูลมีการเปลี่ยนแปลงโดยผู้อื่น\nยืนยันการปรับปรุงข้อมูลหรือไม่` · ThI001 = `ไม่พบข้อมูล` · ThI002 = `โปรดเลือกข้อมูล` · ThNha001 = `กรุณาเลือกรายการที่ต้องการลบ` · ThNha002 = `กรุณาระบุข้อมูลรหัสจังหวัด` · ThNha003 = `กรุณาระบุข้อมูลรหัสอำเภอ` · ThNha004 = ` กรุณาระบุข้อมูลชื่ออำเภอภาษาไทย`

> **BUG (verified): `ThI002` is defined twice.** `includes/validate.js:43` redefines it as `ประมวลผลเสร็จเรียบร้อยแล้ว`, and every master layout loads `main-js.js` first then `validate.js` (`WEB-INF/layouts/master-LeftRight-Layout.jsp:15-16`, `master-SingleCanvas.jsp:29-30`, `master-PopUp.jsp:31-32`, `master-LOV.jsp:30-31`, `master-LeftTopDown-Layout.jsp:15-16`). So `validate.js` wins at runtime: pressing **ลบ** with nothing ticked on CL0I010/CL0I020/CL0I040/CL0I050/CL1I070 shows **"ประมวลผลเสร็จเรียบร้อยแล้ว"** instead of "โปรดเลือกข้อมูล" — the user is told the job succeeded when nothing happened. → Open Question / must not be reproduced in the rewrite.

**Optimistic locking** (group-A screens CL0I010, CL0I020, CL0I040, CL0I050, CL1I070 only — **not** CL0I030, CL1I080 or CL1I090, which carry no `txtLastDate`/`checkLastupd` at all; CL0I030_1Action.java:52 only copies LAST_DATE forward to decide U-vs-I, it never compares). `LAST_DATE` is carried in the form as `txtLastDate`; on open (`Prepare*_1Action`) and on save the Action re-reads the row (`findByPrimary*`) and compares. Mismatch on open → `request.setAttribute("checkLastupdEdit","false")`; mismatch on save → `checkLastupdUpdate="false"` and the JSP asks ThW006, then resubmits with `button1=confirmUpdateAdd` / `confirmUpdateOk` to force the overwrite. So **the legacy system lets the second user overwrite after a confirm prompt** — it does not block.

**Duplicate-key handling.** Save returns a bean with `errorCode` containing `Duplicate`; the Action forwards to `<ID>_1.jsp?mode=aerror`, and the JSP prints a screen-specific Thai alert (per screen below).

---

## 1. CL0I010 — ที่อยู่ กคช.

- Menu: `ที่อยู่ กคช.` (per-screen SA doc says "ข้อมูล กคช." — menu wins).
- Table: **CL_NHA** (`CLQueryUtils.java:1627-1664`, `queryNHA`) — cols NHA_CODE (PK), NHA_TNAME, NHA_ENAME, NHA_ADDRESS, USER_ID, LAST_DATE.
- Search: NHA_CODE exact + NHA_TNAME `LIKE %...%`, order NHA_CODE. No rows → message 00007 `ไม่พบข้อมูล`.
- Save: `CLCtrlLocal.saveCLNha(bean)`; delete from the list = tick rows + ลบ (`CL0I010Action.fwDelete:30-57`), delete from the popup = `CL0I010_1Action.fwDelete:153-175`.
- Fields / maxlength (`CL0I010_1frm.jsp:222-244`): nhaCode 4 (readonly in update mode), nhaTname 50, nhaEname 50, nhaAddress 100.
- Validations (`CL0I010_1frm.jsp:25,36,39`):
  - `รหัส กคช. ซ้ำ กรุณาตรวจสอบ` (duplicate, mode=aerror)
  - `กรุณาระบุข้อมูลรหัส กคช.`
  - `กรุณาระบุข้อมูลชื่อ กคช.`
- Consumers of CL_NHA: modules **cl, ct** only.

## 2. CL0I020 — ข้อมูลสถานที่ (จังหวัด, อำเภอ)

- Table: **CL_LOCATION** (`CLQueryUtils.java:554-600`, `queryLOCATION`) — LOC_CODE, PROV_CODE, AMP_CODE, LOC_NAME, LOC_FULL_NAME, LOC_ABBR_NAME, LOC_STS, USER_ID, LAST_DATE.
- **One table holds both levels**: a province row has `AMP_CODE = '00'`; an อำเภอ/เขต row has AMP_CODE 01..99. `LOC_CODE = PROV_CODE || AMP_CODE`. The query excludes `loc_code != '0000'` (a sentinel/unknown row).
- Radio `statusOption`: 0 = จังหวัด, 1 = อำเภอ/เขต (`CL0I020_1Action.getDataForm:82-131`).
- **LOC_FULL_NAME is composed in code, not entered**:
  - จังหวัด → `"จังหวัด" + locName`
  - PROV_CODE = `"10"` (กรุงเทพฯ) → `"เขต" + locName2 + "  จังหวัด" + locName` (two spaces)
  - otherwise → `"อำเภอ" + locName2 + "  จังหวัด" + locName`
  - `LOC_ABBR_NAME` is set equal to LOC_NAME — code comment: `// เนื่องจากว่าไม่มี abbr_name จึงใส่ชื่อเดียวกับ locname`
- **AMP_CODE auto-generation on add** (`CL0I020_1Action:103-115`): raw SQL
  `select decode(max(amp_code),'','00',max(amp_code)) str from cl_location where prov_code='<prov>' and amp_code<>'00'` then +1, zero-padded to 2. → sequence is derived, not stored; concurrent adds in the same province can collide, and the province code is concatenated into the SQL string (injection surface). Flag for the rewrite.
- `LOC_STS`: stored `A` / `C`; the query maps it to the Thai words for display: `C` → `ยกเลิก`, otherwise `ปกติ` (`CLQueryUtils.java:597`). `PrepareCL0I020_1Action:85` converts back by comparing the **Thai word** `"ปกติ"` — a display string used as a control value; brittle, note it.
- Fields / maxlength (`CL0I020_1frm.jsp`): provCode 2, locName 50, ampprovCode 2, amplocName 50 (readonly), amplocName2 50. `ampCode` input exists but is **commented out of the form** (`:245`) — the code is system-generated.
- Validations:
  - list (`CL0I020frm.jsp:25,54`): `กรุณาเลือกจังหวัดก่อน` (before choosing อำเภอ LOV)
  - popup (`CL0I020_1frm.jsp:371,374,388,392,434`): `กรุณาระบุข้อมูลรหัสจังหวัด` · `กรุณาใส่ข้อมูลชื่อจังหวัด` · `กรุณาเลือกจังหวัดก่อน` · `กรุณาระบุข้อมูลชื่ออำเภอ`
  - duplicate (`:28`): `รหัสจังหวัดซ้ำ กรุณาตรวจสอบ`
- **COMMENTED-OUT (high impact): the whole ลบ path.** `CL0I020Action.java:34-72` — `fwDelete()` and `save(ClProvinceBean)` (calling `cLLocal.saveCLProvince`) are fully commented out. Consequences: (a) จังหวัด/อำเภอ **cannot be deleted** from this screen, only marked `LOC_STS='C'` (ยกเลิก); (b) the dead code targets **CL_PROVINCE**, proving this screen originally maintained CL_PROVINCE before being switched to CL_LOCATION. No remark/date in the code.
- **COMMENTED-OUT (display parse):** `PrepareCL0I020_1Action.java:73-81`, replaced by the line marked `//TONG แก้ไข 20/09/2550`. Old logic split LOC_FULL_NAME on the `เขต`/`อำเภอ` prefix (with a `provCode.equals("10")` Bangkok branch); new logic takes everything after `"จังหวัด"` + 7 chars. → Any row whose LOC_FULL_NAME does not literally contain `จังหวัด` will break the edit popup. Test data must cover it.
- Consumers of CL_LOCATION: **cl, common, ct, dm, np, pm, process, re**.

## 3. CL0I030 — รหัสอำเภอ (menu-commented, still live as a popup)

- Tables: **CL_AMPHUR** joined to **CL_PROVINCE** (`CLQueryUtils.java:1676-1715`, `queryAMPHUR`): `select A.PROV_CODE,B.PROV_TNAME,A.AMP_CODE,A.AMP_TNAME,A.AMP_ENAME,A.LAST_DATE from CL_AMPHUR A, CL_PROVINCE B where A.PROV_CODE=B.PROV_CODE`.
- Writes: `CLCtrlLocal.saveCLAmphur(bean)`, hard delete `CLLocal.deleteCLAmphur(PkProvCode, PkAmpCode)` (`CL0I030Action:73-74`) — **the only group-A screen with a real physical delete**.
- Save flag chosen by whether the row already exists: `NHAConstant.STRING_U` else `STRING_I` (`CL0I030_1Action.java:46-58`). **No optimistic locking** on this screen — `:52` copies the existing LAST_DATE forward but never compares it, so a concurrent edit is overwritten silently and with no ThW006 prompt.
- Fields / maxlength: provCode 2, ampCode 2, ampTname 50 (search screen 30), ampEname 50.
- Validations (`CL0I030_1frm.jsp:200,215,218,221`): `กรุณารอสักครู่... ระบบกำลังประมวลผล` · ThNha002 `กรุณาระบุข้อมูลรหัสจังหวัด` · ThNha003 `กรุณาระบุข้อมูลรหัสอำเภอ` · ThNha004 ` กรุณาระบุข้อมูลชื่ออำเภอภาษาไทย`; list screen no-data alert `ไม่พบข้อมูล` (`CL0I030frm.jsp:18`), delete-nothing-selected ThNha001 (`:162`).
- **DUAL-MASTER PROBLEM (headline finding).** อำเภอ exists in TWO independent places: `CL_LOCATION` (maintained by CL0I020, read by cl/common/ct/dm/np/pm/process/re) and `CL_AMPHUR`+`CL_PROVINCE` (maintained by CL0I030). Table readers: CL_AMPHUR = **cl only**, but CL_PROVINCE = **cl, ct, pc, re**. Nothing synchronises the two. The CL0I030 menu entry was removed but its add popup is still embedded in 9 other-module screens (see `01_screen_inventory.md` §2), so other modules keep writing the legacy pair while CL0I020 maintains the new one. → Open Question for the users: which one is authoritative today?

## 4. CL0I040 — คำนำหน้าชื่อ

- Table: **CL_TITLE** (`CLQueryUtils.java:1726-1763`, `queryTITLE`) — TITLE_CODE, TITLE_NAME, TITLE_ABBR. All three search fields use `LIKE %...%`.
- Note: `LAST_DATE` is written as `java.sql.Date` (day precision) here, not Timestamp (`CL0I040_1Action:133`) — the optimistic-lock compare is therefore only day-accurate on this screen.
- Fields / maxlength: titleCode 3, titleAbbrName 25, titleName **10 on the search screen** (`CL0I040frm.jsp:116`) but **30 in the popup** (`CL0I040_1frm.jsp:245`) → inconsistency; the popup value is the real column limit. Verify against schema in Step 6.
- Validations (`CL0I040_1frm.jsp:26,37,40`): `รหัสคำนำหน้าซ้ำ กรุณาตรวจสอบ` · `กรุณาระบุข้อมูลรหัสคำนำหน้า` · `กรุณาระบุข้อมูลชื่อย่อคำนำหน้า` (ชื่อเต็มไม่บังคับ).
- Consumers of CL_TITLE: **cl, ct, dm, in, np, od, pm, process, rd, re** — the most widely-read CL master table.

## 5. CL0I050 — ข้อมูล Business Unit

- Table: **CL_BUSINESS_AREA** (`CLQueryUtils.java:1774-1826`, `queryClBusinessArea`) — BA_CODE, BA_NAME, USER_ID, LAST_DATE; both search fields `LIKE %...%`.
- **Title correction (resolves the Step-1 open item):** the existing per-screen SA doc calls this "ข้อมูล สช. (แท่ง / Business Area)". `สช.` is wrong here — `สช.` is **CL1I010 / CL_BUSINESS_PLACE**. CL0I050 maintains CL_BUSINESS_AREA, matching the menu label "ข้อมูล Business Unit". Not an open question; report as a fix to the per-screen doc.
  Caveat: the popup's own alerts still say `สช.` (see below) — the legacy screen text itself is inconsistent, so keep the alerts verbatim and flag the wording to the users.
- Fields / maxlength: baCode 4 (readonly in update), baName 50.
- Validations (`CL0I050_1frm.jsp:26,37,40`): `รหัส สช. ซ้ำ กรุณาตรวจสอบ` · `กรุณาระบุข้อมูลรหัส สช. ` · `กรุณาระบุข้อมูลชื่อ สช. ` (trailing spaces are in the source).
- **COMMENTED-OUT: single-row delete limit.** `CL0I050Action.java:43,59-61` — the guard `if (selected.size() == 1) { ... } else { alertMessage(request, "ระบบจะทำการลบได้ครั้งละ 1 รายการเท่านั้น "); }` is commented out, so **multi-row delete is now allowed**. No remark/date. Ask users whether the one-at-a-time rule should come back.
- Consumers of CL_BUSINESS_AREA: **cl, dm, np, pm, re**.

## 6. CL1I070 — ข้อมูลวันหยุด

- Table: **CL_HOLIDAY** (`CLQueryUtils.java:2059-2100`, `queryClHoliday`) — HOL_DATE (PK, stored as a string), HOL_DESC, HOL_TYPE, USER_ID, LAST_DATE.
- `HOL_TYPE` (`CL1I070frm.jsp:108,112`): **`0` = วันเสาร์ - อาทิตย์**, **`1` = วันหยุดนักขัตฤกษ์**. Displayed via `ClHolidayBean.getHoltypeName()`.
- Date handling: the popup shows `holDateT` (Thai/web format, readonly, chosen with a DatePicker) and stores `holDate` converted by `NhaUtil.setDateWebToDateString` (`CL1I070_1Action:97-103`); the list converts back with `MyFunction.setDateStringToDateWeb`.
- Fields / maxlength: holDateT 10 (readonly, DatePicker), holDesc 50.
- Validations: duplicate → `<ID>_1.jsp?mode=aerror` (error 00006 `ไม่สามารถจัดเก็บข้อมูลได้ เนื่องจากข้อมูลซ้ำ`), no rows → `ไม่พบข้อมูล` (`CL1I070frm.jsp:18`), delete-nothing-selected ThI002.
- Odd forward: `CL1I070_1Action:219` closes the popup with `programID=CL1I070_1` (all other paths use `CL1I070`) — line 220 has the commented alternative `//return new ActionForward("/nha/cl/CL1I070_1.jsp?mode=" + mode);`.
- Consumers of CL_HOLIDAY: **cl, process** — i.e. the batch layer (due-date/working-day calculation) is the only real consumer. Confirm exactly which batch in Step 7.

## 7. CL1I080 — กำหนดค่าเริ่มต้นระบบ (HIGHEST cross-module impact in group A)

- Table: **INITIAL_PROGRAM_CONFIG** (name/value pairs). Read on screen open via `ListenerUtils.queryAllInitialProgramConfigs()` (`PrepareCL1I080Action.java:22`), written via `ConfigCtrlLocal` EJB: `CreateInitialProgramConfig` / `UpdateInitialProgramConfig` / `DeleteInitialProgramConfigs` (`CL1I080_1Action.java:122,148`, `CL1I080Action.java:57`).
- **Every save also writes the value into the application-wide `ServletContext`** (`CL1I080_1Action.java:94,165`) and every delete removes it (`CL1I080Action.java:65`) → the change takes effect for all users immediately, without redeploy. This screen is a live production switchboard, not ordinary master data.
- **Protected key `PostingDate`** (`NhaConstants.java:1309` → `DEFAULT_POST_DATE = "PostingDate"`):
  - Delete is blocked: `ห้ามลบรายการ PostingDate ออกจากระบบ` (`CL1I080Action.java:45-46`).
  - Update additionally mutates the JVM-static accounting date: `NhaDateTimeMutator.setDefaultPostDate(...)` (`CL1I080_1Action.java:148-157`, comment `//ถ้ามีการเปลี่ยนแปลง PostingDate ให้แก้ไข DEFAULT_POST_DATE ใน NhaDateTimeUtils`). The same value is loaded at server start by `NhaServletContextListener.java:76-82`, and lazily re-read from `SELECT * FROM initial_program_config WHERE name = ?` if null (`NhaDateTimeUtil.java:1643-1649`).
  - What it does: `NhaDateTimeUtil.getPostDate(date)` **clamps any date earlier than PostingDate up to PostingDate** (`NhaDateTimeUtil.java:1607-1614`, comment `//ถ้าวันที่ส่งเข้ามาอยู่ก่อนวัน DEFAULT_POST_DATE ให้ใช้ DEFAULT_POST_DATE แทน`); if unset it logs `เกิดข้อผิดพลาดในการกำหนดค่า PostingDate : กรุณาตรวจสอบ` and returns null.
  - Blast radius: **165 call sites** of `getPostDate`/`getDefaultPostDate` — ct 99, process 23, pm 4, pc 3, in 3, od 2, cl 2, servlet 1, common(EJB) 1. Changing this one row on CL1I080 moves the SAP posting date for the whole system.
- Messages (`CL1I080_1Action`, all `handleException(...)` popups): `ทำการบันทึกข้อมูลเข้าสู่ระบบ เสร็จสิ้น` (:62 update path, :96 add path) · `ชื่อค่าเริ่มต้นระบบ ที่ต้องการ มีอยู่แล้วในระบบ` (:100, on DuplicateKeyException) · `เกิดข้อผิดพลาด ในการบันทึกข้อมูลเข้าสู่ระบบ` (:102) · `ค้นไม่พบค่าเริ่มต้นระบบ ที่ท่านต้องการแก้ไข ` (:70, on FinderException) · `เกิดข้อผิดพลาด ในการลบ ค่าเริ่มต้นระบบ` (`CL1I080Action.java:74-75`).
- JSP validations: `กรุณาเลือกรายการที่ต้องการลบ` (`CL1I080frm.jsp:40`) · `กรุณาระบุ ชื่อค่าเริ่มต้น` / `กรุณาระบุ ค่าเริ่มต้น` (`CL1I080_1frm.jsp:102,105`).
- Fields / maxlength: name 50 (readonly in edit mode), value 200.
- No search form and no optimistic locking — the whole table is listed every time.
- **Request to IT / user doc:** a dump of INITIAL_PROGRAM_CONFIG with the meaning of every key is required; only `PostingDate` is identifiable from code.
- Consumers: **cl, common, ct, pm, process, servlet**.

## 8. CL1I090 — ข้อมูลหน่วยงาน

- Tables: **FW_ORGANIZATION** (the framework/security org table) outer-joined to **CL_BUSINESS_PLACE** for the display name (`CLQueryUtils.java:2183-2231`, `queryOrganizaByCondition`): `from fw_organization a, CL_BUSINESS_PLACE b where a.BP_CODE(+) = b.BP_CODE`.
  - Note the Oracle `(+)` is on the **left** side (`a.BP_CODE(+) = b.BP_CODE`), i.e. it outer-joins FW_ORGANIZATION, not CL_BUSINESS_PLACE — with `from fw_organization a` first this reads as a mistake; an org whose BP_CODE is null/unknown will be dropped instead of shown. Verify against live data in Step 11.
- Writes: `CLCtrlLocal.saveFwOrganization(bean)` with saveFlag I/U/D (`CL1I090_1Action:56-60`, `CL1I090Action:40-58`). **CL edits a FW_* (framework/authentication) table**, which module `authen` also uses → cross-module write, list it in Step 7.
- Fields: orgCode, orgName, orgAbbr, bpCode (LOV `openLovBpName`), bpName (readonly).
- maxlength inconsistency: orgCode 10 on search (`CL1I090frm.jsp:46`) vs **8** in the popup (`CL1I090_1frm.jsp:60`); bpCode 50 on search vs **5** in the popup; orgName 50 vs 100; orgAbbr 50 vs 50. Popup values are the ones that constrain a save. Reconcile with the schema in Step 6.
- Validations: only ThNha001 `กรุณาเลือกรายการที่ต้องการลบ` (`CL1I090frm.jsp:97`). **No mandatory-field check and no duplicate check on this screen** — saving with an empty orgCode is not blocked client-side. Confirm the DB constraint in Step 6.
- No optimistic locking (no txtLastDate) — last writer wins silently.
- Consumers of FW_ORGANIZATION: **authen, cl, ct, pc, pm**. Consumers of CL_BUSINESS_PLACE: **cl, ct, dm, in, np, od, pc, pm, process, re**.

---

## 9. Group-A summary tables

### Screen → table → who else reads it
| Screen | Table(s) written | Physical delete? | Other modules touching the table |
|---|---|---|---|
| CL0I010 | CL_NHA | yes (flag D) | ct |
| CL0I020 | CL_LOCATION | **no — delete code commented out**; ยกเลิก = LOC_STS 'C' | common, ct, dm, np, pm, process, re |
| CL0I030 | CL_AMPHUR (+reads CL_PROVINCE) | **yes, hard delete** | CL_AMPHUR: none; CL_PROVINCE: ct, pc, re |
| CL0I040 | CL_TITLE | yes (flag D) | ct, dm, in, np, od, pm, process, rd, re |
| CL0I050 | CL_BUSINESS_AREA | yes (flag D, multi-row) | dm, np, pm, re |
| CL1I070 | CL_HOLIDAY | yes (flag D) | process |
| CL1I080 | INITIAL_PROGRAM_CONFIG (+ServletContext +JVM static) | yes, except `PostingDate` | common, ct, pm, process, servlet |
| CL1I090 | FW_ORGANIZATION | yes (flag D) | authen, ct, pc, pm |

### Commented-out logic in group A (ordered by business impact)
| # | Where | What it did | Remark/date in code | Consequence |
|---|---|---|---|---|
| 1 | `CL0I020Action.java:34-72` | entire `fwDelete()` + `save(ClProvinceBean)` → `saveCLProvince` | none | จังหวัด/อำเภอ can never be deleted, only flagged ยกเลิก; also proves the screen once maintained CL_PROVINCE |
| 2 | `CL0I050Action.java:43,59-61` | one-row-at-a-time delete guard + alert `ระบบจะทำการลบได้ครั้งละ 1 รายการเท่านั้น ` | none | bulk delete of Business Unit is now possible |
| 3 | `PrepareCL0I020_1Action.java:73-81` | old LOC_FULL_NAME parser splitting on `เขต`/`อำเภอ` with a `provCode=="10"` branch | `//TONG แก้ไข 20/09/2550` on the replacement line | edit popup now depends on the literal word `จังหวัด` inside LOC_FULL_NAME |
| 4 | `CL0I020_1frm.jsp:245` | the `ampCode` input field | none | อำเภอ code is system-generated and invisible to the user |
| 5 | `CL1I070_1Action.java:220` | alternative forward back to the popup | none | cosmetic |
| 6 | `PrepareCL0I030_1Action.java:88` | forward to `CL0I030_1.jsp?mode=add` | none | cosmetic |
| 7 | `CL0I030frm.jsp:187` | `alert(ThI002)` on the delete button | none | pressing ลบ with nothing selected is silent on this screen |

### Open questions raised by group A
1. `ThI002` collision → users currently see **"ประมวลผลเสร็จเรียบร้อยแล้ว"** when they press ลบ with nothing selected. Confirm the intended message.
2. อำเภอ dual master: CL_LOCATION (CL0I020) vs CL_AMPHUR/CL_PROVINCE (CL0I030, menu-hidden but still reachable as a popup from RE/IN/PC). Which is authoritative? Should the popup keep writing the legacy pair?
3. CL0I050 multi-row delete: restore the one-at-a-time rule or keep bulk delete?
4. CL0I020: should จังหวัด/อำเภอ ever be deletable, or is ยกเลิก (LOC_STS='C') the only intended path?
5. INITIAL_PROGRAM_CONFIG key dictionary — only `PostingDate` is documented by the code; need the business meaning of every other row.
6. CL1I090 has no required-field/duplicate validation and no optimistic lock — intentional?
7. maxlength mismatches between search and detail screens (CL0I040 titleName 10/30, CL1I090 orgCode 10/8, bpCode 50/5, orgName 50/100) — take the popup value, confirm against the schema.
