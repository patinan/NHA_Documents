# CL Module — Step 3: Screen Group B (โครงการ & สินค้าคงเหลือ)

Screens: CL1I010, CL1I020 (+_1, _1_1, _1_2), CL1I021 (+_1), CL1I022 (+_1), CL1I030 (menu-commented), CL1I040 (menu-commented), CL5I010, CL5I020.
REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`. Actions under `nhaWEB/src/nha/cl/action/`, JSP under `nhaWEB/WebContent/nha/cl/`, EJB under `nhaEJB/ejbModule/nha/cl/session/`.
Group A conventions (two-screen CRUD, message/error bundles, ThW/ThI constants, `openerReloadAndClosePopup.jsp`) still apply — see `02_group_a_basic.md` §0. This file records only what is different or new.

---

## 0. Shared framework facts for group B

### 0.1 CORRECTION to Step 2 §0 — there are THREE message catalogues, not two

`02_group_a_basic.md` §0 lists `resources/message.properties` and `resources/error.properties`. A third one exists and is the one group B uses most:

> `NhaAction.handleException(..., errorCode, addmsg, ex)` (`nhaWEB/src/nha/util/action/NhaAction.java:61-82`) does **not** read `error.properties`. It calls `CLCtrlLocal.queryErrorMsg(errorCode)`, whose body is
> `SELECT msg_desc FROM cl_message WHERE msg_code = ?` (`nhaEJB/ejbModule/nha/cl/session/CLCtrlBean.java:1141-1160`),
> then appends `addmsg` and shows the concatenation via `alertMessage(request, ...)`.

So: `Utility.setErrorPage(request, "00001", ...)` → `error.properties`; `rb.getString("00007")` → `message.properties`; `handleException(..., "00009", ...)` → **DB table `CL_MESSAGE`**. Codes used by group B and not resolvable from the repo: `ERROR_CODE_00001`, `00009`, `00010`, `00013`. Their Thai text lives only in `CL_MESSAGE` → must be dumped from the live DB (added to plan step 11 verify pack).

### 0.2 Not every group-B save goes through the EJB

Step 2 assumed all writes go `CtrlUtils.getCL()` → `CLCtrlLocal.save*`. In group B three different write paths coexist:

| path | used by | evidence |
|---|---|---|
| EJB entity beans via `CLCtrlLocal` | CL1I010, CL1I020, CL1I030, CL1I040 | `CL1I010_1Action.java:66`, `CL1I020_1Action.java:267` |
| EJB session methods doing plain JDBC | CL1I021 | `CLCtrlBean.java:2188, 2207` (`updateSaleAgencyClProject` / `updatePostAgencyClProject`) |
| **static JDBC straight from the web tier**, no EJB at all | CL1I022, CL5I010, CL5I020 | `CLQueryUtils.saveClCancelBean:3621`, `CLQueryUtils.processUpdateModelHouse:2391`, `CLQueryUtils.processUpdateSubModelHouse:2819` |

Also note `new CLCtrlBean()` is instantiated as a **plain POJO** in the web tier to call `genSequence` (`CL1I020_1Action.java:192, 274`; `CL1I020_1_1Action.java:40`; `CL1I020_1_2Action.java:36`; `PrepareCL1I020_1Action.java:75`) — bypassing the EJB container entirely.

### 0.3 saveFlag values in group B are NOT the group-A I/U/D set

- **Server-side (`ClProjectBean.saveFlag`)**: `I` = insert, **`E`** = update-with-optimistic-lock (`CL1I020_1Action.java:203` sets `NhaConstants.STRING_E`; `CLCtrlBean.cl1I020SaveTbClProject:1509,1537` branches on `"I"` / `"E"`). There is no `U` and no `D` on this path — project delete is a separate method.
- **Client-side (`flagSaveTable` on grid rows, CL1I020_1 model/sub-model grids)**: `I` (new, unsaved), `E` (queried row that was edited), `Q` (queried, untouched), `D` (new row that was later re-edited). State machine at `CL1I020_1_1Action.java:66-93` and `CL1I020_1_2Action.java:63-91`. Rows flagged `I` or `D` are removed from the grid only; rows flagged `E`/`Q` also produce a DB delete (`CL1I020_1Action.java:360-374, 411-426`).

### 0.4 "Save reported successful even when it failed" — group-wide pattern

Three screens catch the failure, log it, and then unconditionally tell the user the save worked:

| screen | evidence |
|---|---|
| CL1I021 | `CL1I021_1Action.java:76-86` wraps each update in its own `try/catch` that only calls `log.error`; `:94` then always runs `alertMessage(request, "บันทึกข้อมูลเรียบร้อยแล้ว")` |
| CL1I022 | `CL1I022_1Action.java:120-123` catch → `handleException(...)`, then `:124` still runs `alertMessage(request, "บันทึกข้อมูลเรียบร้อยแล้ว")` regardless of outcome (whether the two `alertMessage` calls stack or the second overwrites the first is FWAction behaviour and was not verified) |
| CL1I020 | `CL1I020_1Action.java:262-263` — see §0.5 |

### 0.5 SAP degradation behaviour (CRITICAL)

`CL1I020_1Action.fwSave:257-267`:
```java
try{
    ...
    dataSapPj = CallBapiYmm.getDataBapiYMM008(beanYmm);
} catch(CallSapException sx){
}                                   // <-- empty catch, line 262-263
List stockItemList = getDataSaveClStock(bean, dataSapPj);
ClLocal.cl1I020SaveTbClProject(bean, dataTbClmodel, dataTbClSubmodel, dataSapPj, stockItemList);
```
If SAP is unreachable at save time the exception is swallowed, `dataSapPj` stays `null`, `getDataSaveClStock` returns an empty list (`:486` guard), and the project is saved with **zero CL_STOCK_ITEM rows and no warning of any kind**. Every downstream module (RE booking, CT contract, PC pricing) then sees a project with no houses. → Headline finding; must not be reproduced.
Contrast: the *search* buttons on the same screen do report SAP failures — `fwSapModel:103-110` and `fwSapDisProject:133-138` show `sx.getMessage()` / `ce.getMessage()` verbatim.
`PrepareCL1I020_1Action:144-147` also swallows `CallSapException` silently, but there it only leaves the two SAP grids empty on screen.

---

## 1. CL1I010 — รหัส สช. (Business Place)

- Table: **CL_BUSINESS_PLACE**. Read `CLQueryUtils.queryClBusinessPlace:56-110`:
  `SELECT A.*, (select ba_name from cl_business_area b where A.BA_CODE=B.BA_CODE) ba_name, (select loc_name from cl_location b where a.bp_province=b.prov_code and b.amp_code='00') loc_name FROM CL_BUSINESS_PLACE A where 1=1 [and A.BP_CODE=?] [and A.BP_NAME like ?] order by A.BA_CODE, A.BP_CODE`.
  (An older 3-table outer-join version is commented out at `CLQueryUtils.java:65-67` — same result set, replaced by scalar sub-selects.)
- Write: `CLCtrlLocal.saveClBusinessPlace(bean)` (`CL1I010_1Action.java:66`), saveFlag comes straight off a hidden form field (`:117`), i.e. whatever `PrepareCL1I010_1Action:73` copied out of the grid row.
- LOVs (`PrepareCL1I010_1Action.mapLov:88-122`): `balov` → BA_CODE/BA_NAME; `provinceLov` with filter `(AMP_CODE = '00')` → PROV_CODE/LOC_NAME from **CL_LOCATION** (so CL1I010 depends on CL0I020's master, not on CL_PROVINCE).
- **Derived fields written by the Action, not typed by the user**:
  - `BP_DOC` = `"พม " + <4 digits typed> + "/"` (`CL1I010_1Action.java:118`); read back with `bean.getBpDoc().substring(3,7)` (`PrepareCL1I010_1Action.java:75`) — an existing row whose BP_DOC is shorter than 7 chars throws and the popup dies with error page `00001`.
  - `BP_ADDRESS` is composed from the parts every time (`:129-169`): `<number> ม.<moo> ซ.<soi> ถ.<street> [ต.|แขวง]<district> [อ.|เขต]<amphur> จ.<province> <postcode>`, where the `แขวง`/`เขต` variant is used when `BP_PROVINCE == "10"` (Bangkok). The block that would preserve a hand-edited address in update mode is **commented out** (`:125-128, 170`).
- Fields / maxlength (`CL1I010_1frm.jsp:123-210`): bpCode 5, bpName 50, bpAbbrName 50, bpDoc 4 (numeric), baCode 4 (LOV), bpNumber 10, bpMoo 5 (numeric), bpSoi 200, bpStreet 200, bpDistrict 200, bpAmphur 200, bpPostcode 5 (numeric), bpTel 25. `baName` and (implicitly) province name are readonly LOV outputs.
- Validation — only one, and it is **wrong**: `CL1I010_1frm.jsp:266-281`
  ```js
  var bpCode = form.baCode.value;   // <-- reads baCode into bpCode
  ...
  if(bpCode == '' || bpName == '' || bpDoc == '' ){ alert('กรุณาระบุข้อมูลให้ครบถ้วน'); }
  ```
  `bpCode` (รหัส สช., the primary key) is therefore **never validated**; `baCode` is checked twice. A blank สช. code reaches the save.
- **ลบ does nothing.** The list JSP wires the remove path (`CL1I010frm.jsp:118-127`: confirm `ThW004` → `checkTableCheckBox()` → `submitForm('delete')`), but `CL1I010Action.fwDelete` is **entirely commented out** (`CL1I010Action.java:37-60`, including the `clLocal.deleteClBusinessPlace(selected)` call). No CL-side delete logic exists. What the framework base class does with an un-overridden `fwDelete` could not be read (`FWAction` ships only as bytecode in `WEB-INF/lib/FrameWork.jar`; the class does declare `fwDelete` among its own methods) — so the *observable* outcome is unverified, but no CL code deletes a CL_BUSINESS_PLACE row. → Open Question.
- Popup size 800x450 (`CL1I010frm.jsp:115, 132`).

---

## 2. CL1I020 — ข้อมูลโครงการ (the module's biggest screen)

Table set: **CL_PROJECT** (master) + **CL_MODEL** (แบบบ้าน per project) + **CL_SUB_MODEL** (ทำเล/ชั้น per project) + **CL_STOCK_ITEM** (unit inventory, filled from SAP).

### 2.1 Search (CL1I020.jsp / CL1I020frm.jsp)

`CLQueryUtils.cl1I020QueryTbClProject:836-965` — `FROM CL_PROJECT clp, cl_business_place clb, CL_BUSINESS_AREA cla WHERE clp.BP_CODE = clb.BP_CODE(+) AND clb.BA_CODE = cla.BA_CODE(+)`, filters PROJ_CODE (exact), PROJ_NAME (`%...%`), PROJ_TYPE, PROJ_STATUS, `ORDER BY PROJ_CODE`.
Filters are appended with `EJBUtils.setStringStatement(...)` (string concatenation, not bind variables).

**Code tables, verbatim from both the SQL DECODE and the screen dropdowns (they agree):**

`PROJ_TYPE` (`CLQueryUtils.java:848`, `CL1I020frm.jsp:63-66`, `CL1I020_1frm.jsp:144-150`)
| code | ความหมาย |
|---|---|
| 01 | เอื้ออาทร |
| 02 | เคหะชุมชน |
| 03 | ปรับปรุงชนชน |
| 04 | โครงการพิเศษ |

`PROJ_STATUS` (`CLQueryUtils.java:849`, `CL1I020frm.jsp:73-77`, `CL1I020_1frm.jsp:159-163`)
| code | ความหมาย |
|---|---|
| 00 | โครงการ PRESALE |
| 01 | โครงการใหม่รอจับสลาก |
| 02 | กำลังดำเนินการจับสลาก |
| 03 | เปิดให้ทำสัญญานอกสถานที่ |
| 04 | เปิดให้ทำสัญญา |

`GO_LIVE_FLAG` — screen shows a 5-item dropdown of **numbers** (`CL1I020_1frm.jsp:240-244`) that the Action translates to **letters** before saving (`CL1I020_1Action.GO_LIVE_FLAG:530-541`), and the query translates back (`CLQueryUtils.java:850`):
| dropdown | ความหมาย | stored value |
|---|---|---|
| 00 | ระหว่างก่อสร้าง | `''` (empty string — the mapper has no `"00"` branch, so it falls through to `return ""`) |
| 01 | ก่อสร้างแล้วเสร็จ | `Y` |
| 02 | ส่งมอบแล้ว | `A` |
| 03 | บรรจุเข้าอยู่อาศัยแล้ว | `S` |
| 04 | ยกเลิกโครงการ | `C` |
→ Open Question: `''` vs `NULL` for "ระหว่างก่อสร้าง"; the read-side `DECODE(clp.go_live_flag,'Y','01','A','02','S','03','C','04','00')` (`CLQueryUtils.java:850`) maps *anything else* (including NULL and garbage) to `00`.

**PROJ_STATUS = '04' is a gate used elsewhere**: the "แตก phrase" LOV on the detail screen only lists projects with `proj_status = '04'` (`PrepareCL1I020_1Action.java:185`).

### 2.2 Detail (CL1I020_1) — what one save actually does

`CL1I020_1Action.fwSave:190-297`:
1. If the session holds `dataCkRowCL1I020Tb` (row was clicked) → update: `saveFlag = STRING_E`, PROJ_ID and LAST_DATE carried from the clicked row (`:201-205`).
   Else insert: re-check `cl1I020QueryCkDataTbClProject(projCode)` = `select count(*) from cl_project where proj_code='<concatenated>'` (`CLQueryUtils.java:1347-1378`, **string-concatenated, injectable**); count > 0 → `รหัสโครงการนี้มีอยู่แล้ว` and stop. `saveFlag = STRING_I`, PROJ_ID from the sequence pre-issued at popup open.
2. `INTERFACE_STATUS` is overloaded: if the "แตก phrase" checkbox is ticked it stores the *parent* project's PROJ_ID picked from the LOV; otherwise it stores this project's own **PROJ_CODE** (`:242-249`, with the remark `// แก้ issue 165 วันที่ 15/03/2553 Pat` and the previous line — storing PROJ_ID — commented out just above).
3. Calls SAP **YMM008** for the project's material list (see §0.5 for the swallow).
4. `getDataSaveClStock:478-528` turns each SAP row into a `ClStockItemBean`; per row it calls SAP **YMM002** (`:510`) for that material and stores:
   - `MODEL_CODE` / `SUB_MODEL_CODE` / `HOUSE_NO` parsed out of the material number, **differently per material type** (`:492-501`): `Z050` → model = SAP model or `"0000"`, sub-model = SAP sub-model or `"00000"`, house no = `material.substring(6)`; `ZREN`/`ZSEL`/`Z060` → model = SAP model or `material.substring(7,10)`, house no = `material.substring(10)`.
   - `DELETE_FLAG` from SAP, `STOCK_STATUS` from `BapiUtils.getStatusHouse` (§2.4), `AREA_SIZE` = SAP plan size, `ACTUAL_AREA_SIZE` = SAP actual size, `HOUSE_NO_ACT` = SAP address.
5. `CLCtrlLocal.cl1I020SaveTbClProject(bean, models, subModels, sapRows, stockItems)` (`CLCtrlBean.java:1505-1590`) writes CL_PROJECT, then `cl1I020SaveTbClModel`, `cl1I020SaveTbSubClModel`, `cl1I020SaveTbClStockItem` in the same transaction; on `E` it compares LAST_DATE and throws `RowWasUpdatedException("key มีการ update ไปก่อนหน้านี้แล้ว")` on mismatch (`:1541,1570`) — this is a **hard stop**, unlike group A's confirm-and-overwrite.
6. On ok → forward `backQuery`; on add → new sequence, `clearValue(form)`, stay on the popup.

**Validations** (`CL1I020_1frm.jsp:509-535, checkCommitForm`): `กรุณาระบุรหัสโครงการ` · `กรุณาระบุโครงการ` · if the phrase checkbox is ticked and any of interfaceStatus/projCodePhrase/projNamePhrase is blank → `กรุณาระบุโครงการที่ แตก phrase `. LOV guards: `กรุณาระบุข้อมูล โครงการ` (`:473, 480`), `กรุณากรอก BU` (`:501`), `โปรดเลือกจังหวัดก่อน` (`:777, 795, 812`), `กรุณาเลือกจังหวัดก่อน` (`:953`).
`checkCommitForm` ends with `showModelessDialog(...)` — **IE-only API** (`:534`).

**LOVs on the detail popup** (`PrepareCL1I020_1Action.mapListOfValues:165-223`): `projLov` filtered `proj_status = '04'` (phrase parent); `provinceLov` filtered `AMP_CODE ='00'`; `amphurLov` filtered `DISTRICT_CODE = '00' AND amp_code!='00'` — both against **CL_LOCATION**. Plus `cl1i020_1baLov` / `cl1i020_1bpLov` (BP filtered by the chosen BA) and `re1i030_1modelCodeLov2` filtered by PROJ_ID, all declared in the JSP.

### 2.3 Delete — a physical cascade, guarded by only two tables

`CL1I020Action.fwDelete:71-105` (and the identical block in `executeTable:40-64`):
- for each ticked project: `cl1I020QueryCkDataTbReCustBook(projId, null)` = `select count(*) from re_cust_book where proj_id=?` and `cl1I020QueryCkDataTbCtContract(projId, null)` = `select count(*) from ct_contract where proj_id=?` (`CLQueryUtils.java:1412-1502`). Either > 0 → `ไม่สามารถลบโครงการ <ชื่อโครงการ>  ที่มีการจองอยู่ได้` and abort.
- otherwise `CLCtrlLocal.cl1I020DeleteTbClProject(projId[])` → `CLCtrlBean.java:1694-1738`: for each project it **physically removes every CL_MODEL row, every CL_SUB_MODEL row, every CL_STOCK_ITEM row, then the CL_PROJECT row** (EJB `remove()`, i.e. `DELETE FROM`).
→ One click deletes a project's entire unit inventory permanently. Nothing checks PC_*, DM_*, CL_STOCK_ITEM_CHANGE/_DELETE, CL_CANCEL_PROJ, PM_* or CL_STOCK_MODIFY_LOG. → Headline finding + Open Question (should the rewrite soft-delete?).

**Grid-level deletes swallow failures**: `cl1I020DeleteTbClModel:1661-1672` and `cl1I020DeleteTbClSubModel:1674-1692` catch `RemoveException`/`Exception` and only `log.error` — no rethrow. The Action has already removed the row from the on-screen grid (`CL1I020_1Action.java:364, 367`), so a failed delete looks like a success.

**Guards before a grid delete** (`CL1I020_1Action.executeTableclModel:326-381` / `executeTableclSubModel:383-433`):
- แบบบ้าน: `cl1I020QueryCkDataTbReCustBook(projId, modelId) > 0` → `ไม่สามารถลบข้อมูลแบบบ้านที่จองแล้ว`; MODEL_CODE in (`A001`,`A002`,`A003`) → `ไม่สามารถลบข้อมูลที่เป็นพื้นที่จัดประโยชน์ที่มีการจองแล้ว` (constants `CODE_A001..A003`, `:355`) — note the message says "ที่มีการจองแล้ว" but the check is on the code alone, no booking is verified.
- ทำเล: `cl1I020QueryCkDataTbCtContract(projId, subModelId) > 0` → `ไม่สามารถลบข้อมูลทำเลที่จองแล้ว`. (Bug: `cl1I020QueryCkDataTbCtContract`'s second parameter is compared against `ct_contract.model_id` (`CLQueryUtils.java:1412-1457`) but a **sub_model_id** is passed. The ทำเล guard therefore checks the wrong column.)

### 2.4 CL_STOCK_ITEM.STOCK_STATUS — the module's real state column

Derived from SAP stock buckets by `BapiUtils.getStatusHouse(ur, qi, bl)` (`nhaEJB/ejbModule/bapi/util/BapiUtils.java:440-484`; UR = unrestricted, QI = quality inspection, BL = blocked):

| ur | qi | bl | status | log text (verbatim) | javadoc text (verbatim) |
|---|---|---|---|---|---|
| >0 | 0 | 0 | 0 | บ้านว่าง พร้องขาย | บ้านว่าง |
| 0 | 0 | >0 | 1 | บ้านไม่ว่าง มีการเช่า หรือ จอง | บ้านไม่ว่าง |
| 0 | 0 | 0 | 2 | บ้านมีตัด stock | บ้านโดน block |
| 0 | >0 | 0 | 3 | บ้านมีการปรับปรุง | ปรับปรุง |

Two problems to confirm with the users:
1. **The javadoc and the log disagree for status 2** (`บ้านโดน block` vs `บ้านมีตัด stock`) — and the "blocked" bucket (`bl > 0`) actually produces status **1**, not 2. Status 2 is the *all-zero* case.
2. **Fail-open default.** `getStatusHouse:442` initialises `statusHouse = 0` and has no `else`. Any combination outside the four rows above (e.g. `ur>0 && bl>0`) returns **0 = บ้านว่าง พร้อมขาย**. The sibling `getStatusHouseAddCouseEtc:499-524` adds `else statusHouse = 4; // อื่นๆ` — but CL1I020 calls the fail-open variant (`CL1I020_1Action.java:512`).

### 2.5 CL1I020_1_1 / CL1I020_1_2 — แบบบ้าน and ทำเล popups

Both are grid-editing popups; they do **not** write to the DB — they add/replace a row in the parent form's grid and let CL1I020_1's save persist it.

| | CL1I020_1_1 (แบบบ้าน) | CL1I020_1_2 (ทำเล/ชั้น) |
|---|---|---|
| grid | `CL1I020_1_Tb_ClModel` | `CL1I020_1_Tb_ClSubModel` |
| sequence | `CL_MODEL_SEQ` (`:70, 91`) | `CL_SUBMODEL_SEQ` (`:67, 89`) |
| catalogue lookup on code entry | `cl1I020QueryTbClStdModelByCondition(code.substring(0,2))` → `select m_code, description from CL_STD_MODEL` (`CLQueryUtils.java:966-1003`), fires when length > 1 (`:124`) | `cl1I020QueryTbClStdSubModelByCondition(code)` → `select sm_code, description from CL_STD_SUB_MODEL` (`CLQueryUtils.java:1004-1046`), fires when length == 5 (`:122`) |
| duplicate check | in-grid, `CollectionUtils.search(rows,"modelCode",code)` in add mode → `ข้อมูลแบบบ้านนี้มีอยู้แล้ว` (`:104`, typo verbatim) | same on `subModelCode` → `ข้อมูลทำเลนี้มีอยู้แล้ว` (`:102`, typo verbatim) |
| JSP validations | `กรุณาระบุ รหัสแบบบ้าน` · `กรุณาระบุ แบบบ้าน/อาคาร` · `กรุณาระบุ รหัสแบบบ้าน จำนวน 4 หลัก` (`CL1I020_1_1frm.jsp:99,102,107`) | `กรุณาระบุ รหัสทำเล` · `กรุณาระบุ ทำเล/ชั้น ` · `กรุณาระบุ รหัสทำเล จำนวน 5 หลัก` (`CL1I020_1_2frm.jsp:103,106,111`) |

New master tables discovered here: **CL_STD_MODEL** (`M_CODE`, `DESCRIPTION`) and **CL_STD_SUB_MODEL** (`SM_CODE`, `DESCRIPTION`) — NHA-wide catalogues with no maintenance screen anywhere in module CL. → Open Question: who maintains them?

`fwAdd` on both popups calls `fwOk(...)` and **discards its return value** (`CL1I020_1_1Action.java:114-118`, `CL1I020_1_2Action.java:112-116`), then unconditionally forwards back to `...?mode=add`. So when "เพิ่ม" hits the duplicate branch, the user is returned to a blank add form and the `ข้อมูล...มีอยู้แล้ว` alert is lost.

### 2.6 CL1I020_1 "บันทึกทำเลจาก SAP" (fwProcess)

`CL1I020_1Action.fwProcess:435-476`: takes every row of the SAP sub-model grid, resolves each `SUB_MODEL_CODE` against `CL_STD_SUB_MODEL`, and bulk-inserts into CL_SUB_MODEL via `cl1I020SaveTbSubClModelAll` (`CLCtrlBean.java:1424`). Guard: the project must already exist (`cl1I020QueryCkDataTbClProject(projCode) > 0`), else `กรุณาบันทึกข้อมูลโครงการก่อน`. Success → `ERROR_CODE_00001` (from CL_MESSAGE) + forward `backQuery`.
**Verified in the EJB** (`CLCtrlBean.cl1I020SaveTbSubClModelAll:1424-1457`): it is a bare
`INSERT INTO CL_SUB_MODEL(PROJ_ID,SUB_MODEL_ID,SUB_MODEL_CODE,SUB_MODEL_NAME,USER_ID,LAST_DATE) VALUES(?,?,?,?,?,?)`
in a loop, with a **per-row empty `catch(Exception ex){}`** (`:1447-1448`). So there is no duplicate check, and any row that fails — including a unique-constraint violation — is dropped silently while the user is told the save succeeded.
Related, on the grid path: `cl1I020SaveTbSubClModel:1459-1504` ends `catch(Exception ex){ log.error("", ex); //throw ex; }` (`:1499-1502`) — the rethrow is **commented out**, so sub-model grid save failures are also hidden. Both `cl1I020SaveTbClModel:1338` and `cl1I020SaveTbSubClModel:1459` additionally auto-create a dummy row on every project insert: MODEL_CODE/MODEL_ID `"0000"` (`:1408-1409`) and SUB_MODEL_CODE/SUB_MODEL_ID `"00000"` (`:1490-1493`) — these are the placeholders `getDataSaveClStock` falls back to for SAP rows with no model/sub-model.

---

## 3. CL1I021 — โครงการรับผิดชอบ ฝ่าย บข.

- Purpose: assign two responsible business places to an existing project. It **cannot create, cannot delete** — the entire screen writes exactly two columns.
- Search: `CLQueryUtils.queryClProject:658-736` — a 10-table join over `CL_PROJECT x, cl_business_place y/z/v/s, cl_business_area w, cl_proj_type t1, cl_sub_proj_type t2, cl_plan_project t3, fw_user fw` with `(+)` outer joins, returning the project plus SALE_AGENCY/POST_AGENCY names, PROJ_TYPE_NAME, SUB_PROJ_TYPE_NAME, PLAN_PROJ_NAME, `user_update` + FW_USER name, and `lastdate_update` formatted `dd/mm/yyyy HH24:MI:SS` under `NLS_CALENDAR='THAI BUDDHA'`.
  New tables: **CL_PROJ_TYPE**, **CL_SUB_PROJ_TYPE**, **CL_PLAN_PROJECT**, **FW_USER**. New CL_PROJECT columns: `SALE_AGENCY`, `POST_AGENCY`, `PLAN_PROJ_TYPE`, `USER_UPDATE`, `LASTDATE_UPDATE` (a second last-updated column, separate from `LAST_DATE`).
  Department is derived, not stored: `substr(v.bp_code,1,3)||'00' = s.bp_code(+)` (`:665`).
- Write: `CL1I021_1Action.fwSave:52-98` → `CLCtrlLocal.updateSaleAgencyClProject(projId, saleAgency, userId)` and `updatePostAgencyClProject(...)` (`CLCtrlBean.java:2188, 2207`). Everything else copied into the bean (`:68-71`) is **never used** — dead assignments.
- **Two independent transactions, both failure-blind, then an unconditional success alert** — see §0.4.
- LOV (`PrepareCL1I021_1Action.mapListOfValues:99-142`): both fields use `businessPlaceLov` **hardcoded** to `BP_CODE in ('36700','36400','36500','36600')`. → Open Question: which four สช. are these, and what happens when the org chart changes?
- **Dead code**: `CL1I021Action.clickRow:32-36` forwards to `/nha/pc/prepareCL1I021_1.do` — a *pc* module path, while the mapping exists only in `struts-config-cl.xml` (`:1699-1712`). It is never reached: `CL1I021Action.execute` does not dispatch `clickRow`, and the real row-click path is `executeTable:38-50` → forward `next` → `/nha/cl/prepareCL1I021_1.do?` (`struts-config-cl.xml:1704`). Do not port.
- The list JSP wires a remove path (`CL1I021frm.jsp:99-107`, `ThNha001` / `ThW004`) but `CL1I021Action.executeTable` only handles `isClickedRow()` — **there is no delete branch at all**, provable from source. Ticking rows and pressing ลบ silently does nothing.
- `PrepareCL1I021_1Action.java:87` sets `planProjTypeName` from `bean.getProjTypeName()` — copy-paste, shows the wrong caption.

---

## 4. CL1I022 — โครงการยกเลิก / ปรับลดหน่วยก่อสร้าง

- Tables: **CL_CANCEL_PROJ** (current), **CL_CANCEL_PROJ_H** (history), plus the framework attachment tables via `FwBusinessService` (`FW_FILE`, reference name `CL_CANCEL_PROJ`).
- Search: `CLQueryUtils.queryCancelProject:737-835` — the CL1I021 join plus `CL_CANCEL_PROJ cc` (inner join on PROJ_ID, so only cancelled projects appear), returning `DOC_NO`, `UNIT_CANCEL`, `ACCEPT_DATE` (+ Thai-Buddhist formatted), `BP_START`, and `decode(cc.cancel_status,'1','ยกเลิกก่อสร้าง','2','ปรับลดหน่วย') cancel_status_name` (`CLQueryUtils.java:750`).

  **CANCEL_STATUS code table — the SQL and the screen disagree:**
  | code | SQL DECODE (`CLQueryUtils.java:750`) | radio label (`CL1I022_1frm.jsp:294-295`) |
  |---|---|---|
  | 1 | ยกเลิกก่อสร้าง | ยกเลิกโครงการ |
  | 2 | ปรับลดหน่วย | ปรับลดหน่วยก่อสร้าง |
  → Open Question: which wording is the business one? (menu title says "โครงการยกเลิก/ปรับลดหน่วย").
- Save: `CL1I022_1Action.fwSave:62-128` → `CLQueryUtils.saveClCancelBean(bean, files):3621-3692`, a **static JDBC + `UserTransaction`** path (no EJB):
  - `checkClCancelDoc(projId)` = `select proj_cancel_id from cl_cancel_proj where proj_id = ?` (`:3694`).
  - exists → copy the current row into **CL_CANCEL_PROJ_H** (`queryClProjCancelH` + `insertClCancelProjH:3579`) then `UpdateProjCancelDoc`; not exists → `InsertClCancelProj:3860` with a new id from `clMaxCancleId` = `select max(decode(proj_cancel_id,'',0,proj_cancel_id)) + 1 MAX_ID from cl_cancel_proj` (`:3790`) — a **max+1 running number with no lock**, so two concurrent saves collide.
  - then uploads the PDF through `FwBusinessService.upload(...)` with `sysCode = "CL"`, `referenceName = CL_CANCEL_PROJ`, `referenceId = projCancelId`.
  - has a real `con.rollback()` + `tran.rollback()` on failure (`:3674-3687`) — the only group-B write path that does.
- Attachment rules (`CL1I022_1Action.java:83-101, 130-151`): file mandatory → `กรุณา Upload File ก่อนบันทึกข้อมูล`; exactly one file at a time → `กรุณาลบไฟล์เดิมก่อน แนบได้ครั้งละ 1 ไฟล์เท่านั้น `; PDF only, enforced client-side → `โปรด Upload File ประเภท .pdf เท่านั้น` (`CL1I022_1frm.jsp:100`). Delete is an AJAX call `deleteImage` (`:153-180`) returning JSON, error text `เกิดข้อผิดพลาด ไม่สามารถลบรูปภาพได้`; confirm prompt `ต้องการลบไฟล์  Pdf นี้หรือไม่่` (`CL1I022_1frm.jsp:465`, double ่ verbatim). Other client errors: `เกิดข้อผิดพลาด ไม่สามารถโหลดPdfได้`, `เกิดข้อผิดพลาด ไม่สามารถโหลดวันที่ส่งจดหมายได้`, `เกิดข้อผิดพลาด ไม่สามารถโหลดไฟล์ได้`.
- Validations (`CL1I022_1frm.jsp:57-69`): `กรุณาระบุรหัสโครงการ ` · `กรุณาระบุ สถานะโครงการ ` · `กรุณาระบุ เลขที่บันทึกอนุมัติ ` · `กรุณาระบุ จำนวนหน่วยยกเลิก ` · `กรุณาระบุ วันทีอนุมัติ ` (trailing spaces and the typo "วันที" verbatim).
- `BP_START` (หน่วยงานผู้เริ่มเรื่อง) is auto-filled from the logged-in user, not typed: `queryBpShortName(userId)` = `select bp_short_name from cl_business_place where bp_code in (select bp_code from fw_organization a, fw_user b where b.org_code=a.org_code and b.userid=?)` (`CLQueryUtils.java:3742`), readonly on screen (`CL1I022_1frm.jsp:334`). New column: `CL_BUSINESS_PLACE.BP_SHORT_NAME`.
- LOV: `projAgentLov` returning 11 fields at once (`PrepareCL1I022_1Action.java:89-118`).
- **Cross-module consumer (evidence):** module CT reads this table. `nha/ct/action/query/utils/CTQueryUtils1.java:6049, 6058, 6067` all contain
  `select decode(cc.material_number,'','',decode(pc.cancel_status,'2','P63','1','P62')) from CL_STOCK_CANCEL cc, CL_CANCEL_PROJ pc where cc.proj_id = pc.proj_id and ct.material_number = cc.material_number`
  — i.e. CL1I022's `CANCEL_STATUS` decides the PO reason code shown on CT screens: **1 → P62, 2 → P63** (`PO_REASON_CODE`). It is joined through **CL_STOCK_CANCEL**, which is written by CL5I040 (group D) — so CL1I022 and CL5I040 are two halves of one business event. Confirm in step 5.
- `PrepareCL1I022_1Action` also serves an AJAX `loadPdfListById` action (`:47-49`).

---

## 5. CL1I030 — แบบบ้าน/อาคาร (menu-commented) — **write path is fully disabled**

- List: `CLQueryUtils.queryClModel:1838-1880` = `select * from CL_MODEL where 1=1 [MODEL_CODE] [MODEL_NAME] order by MODEL_CODE`.
- Class extends `FWAction` directly, not `NhaAction` (`CL1I030Action.java:17`) — so no user/program logging and no `handleException`.
- **Every save/update/delete is impossible.** `CL1I030_1Action` calls `CLCtrlLocal.saveClModel(bean)`; the EJB implementation `CLCtrlBean.saveClModel:799-839` has **all three branches commented out**:
  - `"I"` → the `home.create(...)` block is commented (`:804-810`) → `obj` stays `null` → falls through to `obj.setModelName(...)` at `:833` → **NPE**
  - `"U"` → `home.findByPrimaryKey(...)` commented (`:812-819`) → same NPE
  - `"D"` → finder commented (`:821-828`) but `obj.remove()` at `:829` is **not** → **NPE**
  The NPE is wrapped as `Exception(" Error saveClModel ...")` and surfaces to the user as error page `00003` (add) / `00004` (update) / `00002` (delete).
  Likewise `findByPrimaryClModel:780-797` has its finder commented (`:785-790`) and always returns an **empty bean**.
- Consistent with that, the optimistic-lock comparison on the screen is dead by construction: `Date lastupdDB = null;// beanDB.getLastDate();` (`CL1I030_1Action.java:77` and `:217`), so `checkLastupdUpdate="false"` can never fire.
- **Reachability**: unlike CL0I030 (which is menu-commented but still opened as a popup from 9 other-module JSPs — see `01_screen_inventory.md`), `prepareCL1I030` / `CL1I030_1` appear **only** in `CL1I030frm.jsp`. Nothing else links to it. Same for CL1I040. → CL1I030 and CL1I040 are genuinely unreachable, and were commented out of the menu because they were already broken.
- Messages, still worth keeping for the rewrite: `รหัส แบบบ้าน/อาคารซ้ำ กรุณาตรวจสอบ` (`CL1I030_1frm.jsp:26`) · `กรุณาระบุข้อมูลรหัสแบบบ้าน/อาคาร` (`:37`) · `กรุณาระบุข้อมูลแบบบ้าน/อาคาร` (`:40`).
- **Design flaw independent of the above**: the screen keys CL_MODEL by `MODEL_CODE` alone (`findByPrimaryClModel(String modelCode)`, `FieldComparator("modelCode")`), but CL_MODEL is **per project** — `cl1I020QueryTbClModel` reads it as `select * from cl_model where proj_id = '...'` (`CLQueryUtils.java:1503`) and the working delete path uses the composite `ClModelPK(projId, modelId)` (`CLCtrlBean.java:1665`). The entity primary key is now confirmed composite: `nha/cl/entity/ClModelPK.java:6-14` declares `{projId, modelId}` and the working delete path builds `new ClModelPK(ProjId, pkModelId[i])` (`CLCtrlBean.java:1665`). A single-argument `findByPrimaryClModel(modelCode)` can therefore never match a real row — CL1I030 was keyed wrongly quite apart from the commented-out code.
- Same for CL1I040: `nha/cl/entity/ClSubModelPK.java:6-14` declares `{projId, subModelId}`, but `findByPrimaryCLSubModel` builds `new ClSubModelPK(modelCode, subModelCode)` (`CLCtrlBean.java:848`) — model code passed as project id, sub-model code passed as sub-model id. The working path uses `new ClSubModelPK(beanPj.getProjId(), bean.getSubModelId())` (`CLCtrlBean.java:1474`).

---

## 6. CL1I040 — ทำเล/ชั้น (menu-commented) — **save was deleted from the interface**

- Table: **CL_SUB_MODEL**, keyed `(MODEL_CODE, SUB_MODEL_CODE)` via `nha.cl.entity.ClSubModelPK`.
- `CL1I040_1Action.save:140-150` contains
  ```java
  ClSubModelBean returnBean = null;//CLLocal.saveCLSubModel(bean);
  ```
  and the caller immediately does `returnBean.isCompleteFlag()` → **guaranteed NullPointerException on every เพิ่ม / ตกลง / ลบ**.
- The reason is visible one layer down: `saveCLSubModel` is **commented out of the local interface** — `nhaEJB/ejbModule/nha/cl/session/CLCtrlLocal.java:97`
  ```java
  // public ClSubModelBean saveCLSubModel(ClSubModelBean bean) throws CreateException, FinderException, Exception;
  ```
  while the implementation still exists, whole, commented out in `CLCtrlBean.java:861-905`, closed by the remark `//End CL1I040 24/06/2005` (`:906`). So the web-tier comment was **forced** by removing the method from the interface — this was a deliberate decommissioning, dated 2005, not an accident.
- Same `Date lastupdDB = null;//beanDB.getLastDate();` disabling of the optimistic lock (`CL1I040_1Action.java:77, 217`).
- `findByPrimaryCLSubModel:842-859` does run its finder but the `bean.setLastDate(obj.getLastDate())` line is commented (`:853`), so it too returns an empty bean.
- Messages to preserve: `ข้อมูลซ้ำ กรุณาตรวจสอบ` (`CL1I040_1frm.jsp:26`) · `กรุณาระบุข้อมูลแบบบ้าน/อาคาร` (`:38`) · `กรุณาระบุข้อมูลรหัสทำเล/ชั้น` (`:41`) · `กรุณาระบุข้อมูลชื่อทำเล/ชั้น` (`:44`).
- `CL1I040Action.fwDelete:34-60` (list-screen bulk delete) routes through the same broken `save()` → also NPE.

---

## 7. CL5I010 — แก้ไขแบบบ้าน (the module's widest write)

Single-form screen (no list/popup pair), wired in `struts-config-ct-fe5.xml` (see `01_screen_inventory.md`).

**Flow** (`CL5I010Action.fwOk:49-108`):
1. Build the new material number: `newMaterialNo = projCode + newModelCode + houseNo` (`:72`).
2. SAP **YMM002** on the new material to read its `MAT_TYPE` (`:73-74`).
3. `queryCountMaterialNoInClStockItem(newMaterialNo)` = `select count(*) from cl_stock_item where cl_material_no='...'` (`CLQueryUtils.java:2330`). Zero → `ไมีมี Material number นี้ ใน Stock` (typo verbatim) and stop.
4. `queryCountIsActive(materialNumber)` = `select count(*) from ct_contract where material_number='...' and CT_STATUS_CODE in ('A01','A03','A05')` (`CLQueryUtils.java:2360`). If there **is** an active contract and the old and new MAT_TYPE differ → `ไม่สามารถแก้ไขได้ เนื่องจากมีสัญญา Active อยู่ และมี Mattype ไม่ตรงกัน`. (So an active contract *is* allowed through as long as the material types match.)
   → New code set for step 8: `CT_CONTRACT.CT_STATUS_CODE` A01 / A03 / A05 = "active" as far as CL is concerned.
5. `CLQueryUtils.processUpdateModelHouse(...)` (`:2391-2694`) — **25 sequential UPDATE statements in one manual transaction**, every one built by string concatenation:

   | # | table | module | set |
   |---|---|---|---|
   | 2.1 | RE_CUST_BOOK | RE | MODEL_ID |
   | 2.2 | RE_BLOCK_LIST | RE | MODEL_ID |
   | 2.3 | PC_LP_LEASE | PC | MODEL_ID |
   | 2.4 | PC_LP_LEASE_ITEM | PC | MODEL_ID |
   | 2.5 | PC_LEASE_PAY_ADD | PC | MODEL_ID |
   | 2.6 | PC_LP_SET | PC | MODEL_ID |
   | 2.7 | PC_SET_INSTALMENT | PC | MODEL_ID |
   | 2.8 | PC_CONDITION_PAYMENT | PC | MODEL_ID |
   | 2.9 | PC_CONDPAY_DET | PC | MODEL_ID |
   | 2.10 | PC_SET_LEASE | PC | MODEL_ID |
   | 2.11 | CT_ATTACH | CT | MODEL_ID |
   | 2.12 | CT_AT_LP_ITEM | CT | MODEL_ID |
   | 2.13 | **CT_CONTRACT** | CT | MODEL_ID **+ MATERIAL_NUMBER** |
   | 2.14 | **CT_CONTRACT_H** | CT | MODEL_ID **+ MATERIAL_NUMBER** |
   | 2.15 | CT_FIXED_CONTRACT | CT | MODEL_ID |
   | 2.16 | CT_LEASE_ITEM | CT | MODEL_ID |
   | 2.17 | CT_LP_LEASE | CT | MODEL_ID |
   | 2.18 | CT_LP_LEASE_ITEM | CT | MODEL_ID |
   | 2.19 | CT_SUB_LEASE | CT | MODEL_ID |
   | 2.20-2.23 | DM_TR_RFG, DM_TR_RFG1, DM_TR_RFG2, DM_TR_RFG3 | DM | MODEL_ID |
   | 2.24 | DM_TR_TIME | DM | MODEL_ID |
   | 2.25 | **CL_STOCK_ITEM** | CL | `delete_flag='Y'` on the OLD material; `delete_flag=null` on the NEW material |

   The house key is matched by a **different column per table** (`house_no`, `house_id`, `agent_house_id`, `house_no_std`, or `between plan_house_id and plan_house_id_to`) — see the per-statement citations in `CLQueryUtils.java:2404-2691`.
6. Audit: `insertCLChangeLog(seq, "1", ...)` → **CL_STOCK_MODIFY_LOG**, `CHANGE_TYPE='1'` for CL5I010 (`CLQueryUtils.java:2725-2755`). Sequence is `select max(STOCK_LOG_PK) FROM CL_STOCK_MODIFY_LOG` + 1 via `CTCtrlBean.genSeq` (`CL5I010Action.java:85`) — again max+1, no lock.
7. `แก้ไขข้อมูลเรียบร้อยแล้ว`, form reset.

**Transaction safety — Open Question.** `processUpdateModelHouse` does `conn.setAutoCommit(false)` (`:2400`), commits after statement 2.25 (`:2690`), and its `catch` block only rethrows (`:2692-2693`). There is **no `rollback()` anywhere in the method**. Worse, the `finally` calls `closeResources(rs, ptmX, conn)` **26 times, each passing the same connection** (`:2695-2720`) — the first call closes it and the remaining 25 operate on a closed connection. What a half-finished cascade leaves behind therefore depends on the JDBC driver/pool's close-without-commit behaviour, which cannot be determined from the source. → Open Question for IT; it decides whether a failed CL5I010 leaves RE/PC/CT/DM pointing at a model that CL no longer has.

**LOVs** (`PrepareCL5I010Action.mapLovCL5I010:31-110`): `projLov` filtered `proj_code in (select proj_code from cl_stock_item)`; `model1Lov` twice (current and new model); `lovHouseNo` joining CT + CL_MODEL + CL_SUB_MODEL and returning HOUSE_NO_STD, material_number, sub_model_code/name, cust_code, cust, mat_type.
**Validations** (`CL5I010frm.jsp:317-370`): `โครงการกรุณากรอกข้อมูลโครงการก่อน` (word order verbatim, 3 places) · `โครงการกรุณากรอกข้อมูลแบบบ้านก่อน` · `กรุณาระบุแบบบ้าน/อาคาร ใหม่ก่อน` · double-submit guard `กรุณารอสักครู่... ระบบกำลังประมวลผล`.
Error surface: any exception → `มีข้อผิดพลาดเกิดขึ้น : <exception.toString()>` shown raw to the end user (`CL5I010Action.java:101`).

---

## 8. CL5I020 — แก้ไขทำเล ชั้น

Same shape as CL5I010, one level down (sub-model instead of model).

- **Extra step first**: the ปุ่ม `callBapiByMaterial` (`CL5I020Action.java:113-148`) calls SAP **YMM002** on the current material and takes `OLD_MATERIAL` as the target sub-model code; if SAP returns blank it falls back to `"00000"` (`:127-131`). It then resolves that code to a SUB_MODEL_ID inside the project via `getClSubModelByProjId` (`CLQueryUtils.java:2786`). So the operator does **not** choose the new ทำเล — SAP does.
- Guards (`fwOk:56-111`): `queryCountSubModelInClSubModel(projId, argSubModelCode)` (`CLQueryUtils.java:2757`) = 0 → `กรุณาติดต่อ ทน เพื่อตรวจสอบ sub_model_code`; `queryCountIsActive(materialNumber)` ≠ 0 → `ไม่สามารถแก้ไขได้ เนื่องจากมีสัญญา Active อยู่`. Note this guard is **stricter than CL5I010's** — here any active contract blocks the change outright.
- `CLQueryUtils.processUpdateSubModelHouse:2819-...` — same manual-transaction cascade, ~19 statements, setting `SUB_MODEL_CODE` on the CL tables and `SUB_MODEL_ID` on the CT/DM tables:
  CL_STOCK_ITEM · **CL_STOCK_ITEM_CHANGE** · **CL_STOCK_ITEM_DELETE** · CT_ATTACH · CT_AT_LP_ITEM · CT_CONTRACT · **CT_CONTRACT_DELETE** · CT_CONTRACT_H · CT_LEASE_ITEM · CT_LP_LEASE_ITEM · CT_SUB_LEASE · DM_TR_RFG / RFG1 / RFG2 / RFG3 · DM_TR_TIME.
  Three CL tables not seen anywhere else yet: **CL_STOCK_ITEM_CHANGE** (remarked at `:2840` as "พน.ทน สร้างเพื่อเก็บ สถานะการเปลี่ยนแปลง สถานะ stock จาก 0 เป็น 3 หรื่อ จาก 3 เป็น 0" — i.e. it tracks STOCK_STATUS 0↔3 transitions) and **CL_STOCK_ITEM_DELETE**, plus CT_CONTRACT_DELETE.
  Same missing-rollback / repeated-`closeResources(conn)` pattern as CL5I010.
  **Suspected bug**: `update DM_TR_RFG set sub_model_id = '<newSubModelId>' where ... and sub_model_id = '<subModelCode>'` (`CLQueryUtils.java:2975`) compares an **ID column against a CODE value** — the DM updates likely match nothing. Same shape in the RFG1/2/3 statements. → Open Question / verify against live data.
- Audit: `insertCLChangeLog(seq, "2", ...)` — `CL_STOCK_MODIFY_LOG.CHANGE_TYPE = '2'` for CL5I020 (`CL5I020Action.java:93`).
- **Two LOV filters that are almost certainly dead** (`PrepareCL5I020Action.java:100`), added to the `lovHouseNoAndSubModel` SQL as a WHERE fragment:
  ```
  (stk.delete_flag <> 'y' or nvl(stk.delete_flag,'n') = 'n') and substr(stk.model_code,1,1) not in ('a','b','c')
  ```
  The literals are lowercase; the stored values are uppercase (`DELETE_FLAG='Y'` is what CL5I010 writes at `CLQueryUtils.java:2673`; model codes are `A001`-style, `CL1I020_1Action.java:355`). The LOV SQL (`WEB-INF/xml/sqlLov.xml:3162-3178`) applies no `LOWER()`. Under default Oracle case-sensitive comparison both conditions are always true, so **deleted stock rows and จัดประโยชน์ (A/B/C) rows still appear in the house LOV**. → Open Question (confirm NLS_COMP/NLS_SORT settings before calling it a bug).
- Validations (`CL5I020frm.jsp:309-368`): `กรุณากรอกข้อมูลโครงการก่อน` · `กรุณากรอกข้อมูลแบบบ้านก่อน` · `กรุณากรอกข้อมูลเลขที่อ้างอิงการแก้ไขก่อน` · `กรุณากรอกข้อมูลสาเหตุการแก้ไขก่อน` · `กรุณารอสักครู่... ระบบกำลังประมวลผล`.
- Unlike CL5I010, `fwOk` does **not** reset the form after success (`:109-110`).

---

## 9. Summary tables

### 9.1 Screen → tables → who else depends on them

| screen | writes | reads | notable downstream |
|---|---|---|---|
| CL1I010 | CL_BUSINESS_PLACE | CL_BUSINESS_AREA, CL_LOCATION | สช. code used across every module |
| CL1I020 | CL_PROJECT, CL_MODEL, CL_SUB_MODEL, **CL_STOCK_ITEM** | CL_BUSINESS_PLACE/AREA, CL_LOCATION, CL_STD_MODEL, CL_STD_SUB_MODEL, SAP YMM008/YMM002/ZPS I004 | RE booking, CT contract, PC pricing all key off PROJ_ID/MODEL_ID/CL_MATERIAL_NO |
| CL1I021 | CL_PROJECT.SALE_AGENCY, .POST_AGENCY | CL_PROJ_TYPE, CL_SUB_PROJ_TYPE, CL_PLAN_PROJECT, FW_USER, CL_BUSINESS_PLACE | (unknown consumer — check in step 7) |
| CL1I022 | CL_CANCEL_PROJ, CL_CANCEL_PROJ_H, FW_FILE | CL_PROJECT + the CL1I021 join, CL_BUSINESS_PLACE.BP_SHORT_NAME, FW_ORGANIZATION, FW_USER | **CT** (`CTQueryUtils1.java:6049,6058,6067`) → PO reason code P62/P63 |
| CL1I030 | (nothing — write path NPEs) | CL_MODEL | — |
| CL1I040 | (nothing — write path NPEs) | CL_SUB_MODEL | — |
| CL5I010 | 25 tables across RE/PC/CT/DM/CL + CL_STOCK_MODIFY_LOG | CL_STOCK_ITEM, CT_CONTRACT, SAP YMM002 | everything that stores MODEL_ID or MATERIAL_NUMBER |
| CL5I020 | ~19 tables across CT/DM/CL + CL_STOCK_MODIFY_LOG | CL_SUB_MODEL, CT_CONTRACT, SAP YMM002 | everything that stores SUB_MODEL_ID |

### 9.2 Commented-out / disabled logic in group B, by business impact

| # | what | where | consequence |
|---|---|---|---|
| 1 | `saveCLSubModel` removed from the EJB local interface, implementation commented out, remark `//End CL1I040 24/06/2005` | `CLCtrlLocal.java:97`, `CLCtrlBean.java:862-903` | CL1I040 (ทำเล/ชั้น master) cannot save/update/delete at all — NPE. Screen decommissioned in 2005. |
| 2 | all three EJB branches of `saveClModel` commented out; `findByPrimaryClModel` finder commented out | `CLCtrlBean.java:780-838` | CL1I030 (แบบบ้าน/อาคาร master) same — every action NPEs |
| 3 | `Date lastupdDB = null;// beanDB.getLastDate();` | `CL1I030_1Action.java:77,217`; `CL1I040_1Action.java:77,217` | optimistic locking on both screens is dead code |
| 4 | whole `fwDelete` body incl. `clLocal.deleteClBusinessPlace(selected)` | `CL1I010Action.java:37-60` | ปุ่มลบ on รหัส สช. has no CL-side implementation |
| 5 | empty `catch(CallSapException sx){}` in the project save | `CL1I020_1Action.java:262-263` | project saved with zero CL_STOCK_ITEM rows when SAP is down, silently |
| 6 | `if(STRING_EJB_U.equals(saveFlag)) bean.setBpAddress(form...)` block | `CL1I010_1Action.java:125-128,170` | a hand-corrected BP_ADDRESS is overwritten by the recomposed string on every update |
| 7 | `bean.setInterfaceStatus(form.get(PROJ_ID))` replaced by PROJ_CODE, remark `// แก้ issue 165 วันที่ 15/03/2553 Pat` | `CL1I020_1Action.java:246-248` | INTERFACE_STATUS holds a PROJ_CODE for normal projects but a PROJ_ID for phrase children — two different key spaces in one column |
| 8 | 3-table outer-join version of the สช. list query | `CLQueryUtils.java:65-67` | none (replaced by scalar sub-selects) |
| 9 | remove-row block in the list JSP | `CL1I022frm.jsp:120-123` | ลบ deliberately withdrawn from CL1I022 |
| 10 | `PERMIT_NO` / `PERMIT_DATE` field handling | `CL1I020_1Action.java:237,240`; `PrepareCL1I020_1Action.java:59,61-62,111,113-114` | two CL_PROJECT columns are no longer captured by the screen |
| 11 | `CL1I021Action.clickRow` → `/nha/pc/prepareCL1I021_1.do` | `CL1I021Action.java:32-36` | dead method pointing at a non-existent module path; do not port |

### 9.3 Open Questions raised by group B

1. `CL_MESSAGE` must be dumped from the live DB — the Thai text of error codes 00001/00009/00010/00013 exists nowhere in the repo.
2. CL1I020 delete physically removes CL_MODEL + CL_SUB_MODEL + CL_STOCK_ITEM + CL_PROJECT with only RE_CUST_BOOK/CT_CONTRACT as a guard. Is that the intended business rule, or should the rewrite refuse/soft-delete?
3. `getStatusHouse` fails open to 0 (บ้านว่าง) for unmatched UR/QI/BL combinations, and its javadoc contradicts its log text for status 2. Which is the business truth?
4. CL5I010 / CL5I020 have no rollback in a 25-statement cross-module cascade. What is the agreed recovery when one statement fails?
5. `DM_TR_RFG*` in `processUpdateSubModelHouse` compares `sub_model_id` against a sub-model **code** — do those DM updates ever match a row?
6. CL5I020's house LOV filters use lowercase literals against uppercase data; are deleted / จัดประโยชน์ units meant to be selectable?
7. CL1I021's two LOVs are hardcoded to `BP_CODE in ('36700','36400','36500','36600')`. Which สช. are these and what is the maintenance plan?
8. CANCEL_STATUS 1 = "ยกเลิกก่อสร้าง" (SQL) or "ยกเลิกโครงการ" (screen)?
9. `CL_STD_MODEL` / `CL_STD_SUB_MODEL` have no maintenance screen in CL. Who owns them?
10. `CL_CANCEL_PROJ.PROJ_CANCEL_ID` and `CL_STOCK_MODIFY_LOG.STOCK_LOG_PK` both use `max()+1` with no lock. Confirm whether collisions have been seen.
11. CL1I010's only client-side validation reads `baCode` into the `bpCode` variable, so รหัส สช. is never checked. Has a blank/duplicate สช. code ever been created?
12. CL1I020 `GO_LIVE_FLAG` stores `''` for "ระหว่างก่อสร้าง" — which Oracle collapses to **NULL** for VARCHAR2, and the read-side DECODE default `'00'` is exactly what makes the round-trip work. Confirm NULL is the intended representation of "ระหว่างก่อสร้าง" (rather than a missing value), and check for rows holding letters outside Y/A/S/C.

### 9.4 Carry-forward for later steps

- **Step 6 (data model)**: `ClModelPK = {projId, modelId}` and `ClSubModelPK = {projId, subModelId}` are already resolved (§5); still confirm the `ClProject` / `ClStockItem` entity PKs. Add saveFlag values `E` (server) and the `I/E/Q/D` grid machine to the saveFlag question. New tables to cover: CL_STD_MODEL, CL_STD_SUB_MODEL, CL_PROJ_TYPE, CL_SUB_PROJ_TYPE, CL_PLAN_PROJECT, CL_CANCEL_PROJ, CL_CANCEL_PROJ_H, CL_STOCK_MODIFY_LOG, CL_STOCK_ITEM_CHANGE, CL_STOCK_ITEM_DELETE, CL_STOCK_CANCEL, CL_MESSAGE.
- **Step 7 (cross-module)**: CL5I010/CL5I020's cascade lists in §7/§8 are the outbound evidence table, already with file:line. CT's read of CL_CANCEL_PROJ (`CTQueryUtils1.java:6049,6058,6067`) is inbound evidence for CL1I022. Still to find: who reads `CL_PROJECT.SALE_AGENCY` / `.POST_AGENCY`.
- **Step 8 (state model)**: the two real candidates are now confirmed — `CL_PROJECT.PROJ_STATUS` (00-04, set only by CL1I020, read as a gate by other modules) and `CL_STOCK_ITEM.STOCK_STATUS` (0-3, set from SAP by CL1I020 and changed by CL5I030/CL5I040 in group D). `CL_PROJECT.GO_LIVE_FLAG` (''/Y/A/S/C) is a third, smaller one.
