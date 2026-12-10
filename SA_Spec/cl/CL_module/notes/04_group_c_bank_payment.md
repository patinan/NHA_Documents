# CL Module — Step 4: Screen Group C (ธนาคาร & ช่องทางรับชำระ)

Screens: CL1I050 ข้อมูลธนาคาร · CL1I051 ข้อมูลบัญชีธนาคาร การเคหะ (+_1) · CL1I060 สาขาธนาคาร (menu-commented, +_1) · CL2I010 กำหนดช่องรับชำระที่ counter (+_1, _2).
REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`. Actions `nhaWEB/src/nha/cl/action/`, JSP `nhaWEB/WebContent/nha/cl/`, EJB `nhaEJB/ejbModule/nha/cl/session/`, query `nhaWEB/src/nha/cl/action/query/utils/CLQueryUtils.java`.
Group A conventions (`02_group_a_basic.md` §0) and group B corrections (`03_group_b_project_stock.md` §0: three message catalogues, four write paths, "save reported successful even when it failed") still apply. This file records only what is different or new.

Menu titles verbatim from the deployed `nhaWEB/WebContent/WEB-INF/xml/cl_menu.xml`:
| ref_id | menu `<value>` | menu line | state |
|---|---|---|---|
| CL1I050 | ข้อมูลธนาคาร | `cl_menu.xml:46-49` | live |
| CL1I051 | ข้อมูลบัญชีธนาคาร การเคหะ | `cl_menu.xml:51-54` | live |
| CL2I010 | กำหนดช่องรับชำระที่ counter | `cl_menu.xml:76-79` | live |
| CL1I060 | สาขาธนาคาร | `cl_menu.xml:166-168` | **commented out** (`<!--attribute> ... </attribute-->`) |

---

## 0. Shared facts / corrections established in step 4

### 0.1 CORRECTION to plan step 7(b) — another module DOES call `CLQueryUtils` directly

The plan states "no other module imports CLQueryUtils directly — verified". That is **false**:

> `nhaWEB/src/nha/od/action/query/utils/ODQueryUtils.java:2105`
> `List ClBankBeanList = CLQueryUtils.cl1I050QueryClBank(bean.getBankCode(), null, odBankDetailBean.getBankBrCode(), null);`

OD calls CL's bank query inside its own bank-file import loop to resolve `BANK_BR_NAME` for each `OD_BANK_DETAIL` row (`ODQueryUtils.java:2092-2113`, cached in a local `HashMap`). It takes `get(0)` of the result and CL's query applies **no `DELETE_FLAG` filter**, so a branch cancelled in SAP can still supply the name. Step 7 must re-run the sweep for `CLQueryUtils.` across all modules instead of trusting the earlier "verified" note.

Also for the step-7 carry-forward, **imports seen, usage unverified** (do not overclaim from an import line): `CL1I051_1Action.java:26-28` imports `nha.ct.action.CT4I000_1Action`, `nha.ct.action.query.utils.CTQueryUtils1`, `nha.ct.bean.CT4I010PoCustDetailBean`; `PrepareCL1I051_1Action.java:22-28` imports `CTQueryUtils1`, `nha.ct.bean.Ct3i100_1_7Bean`, `nha.pc.bean.PcProjectDetBean`. None of them is referenced in the method bodies read.

### 0.2 CLCtrl is CMT with `Required` on every method

`nhaEJB/ejbModule/META-INF/ejb-jar.xml:16137-16143`:
```xml
<container-transaction>
  <method><ejb-name>CLCtrl</ejb-name><method-name>*</method-name></method>
  <trans-attribute>Required</trans-attribute>
</container-transaction>
```
Consequence used in §1.3: every `CLCtrlBean` method runs in a container transaction, but the CL code throws **checked** exceptions (`throw new Exception(...)`) and never calls `setRollbackOnly()`. Under EJB CMT semantics a checked application exception does **not** roll the transaction back, so the JDBC statements already executed inside such a method commit.

### 0.3 Group C is the module's SAP-inbound + POS-configuration corner

- CL1I050 is the only CL screen whose data comes **wholly from SAP** (BAPI `BAPI_ZAP_I_004`) and is never typed by a user.
- CL1I051 is the only CL screen that writes into **another module's table** as its primary target (`PM_MAPPING_BANK`) and it is the only CL screen with a real `UserTransaction` + `rollback()`.
- CL2I010 is the only CL screen whose output gates a **different module's whole program** (PM รับชำระ).

---

## 1. CL1I050 — ข้อมูลธนาคาร

Files: `CL1I050Action.java` (102), `PrepareCL1I050Action.java` (20), `CL1I050_1Action.java` (290), `PrepareCL1I050_1Action.java` (70); `CL1I050.jsp`, `CL1I050frm.jsp`, `CL1I050_1.jsp`, `CL1I050_1frm.jsp`. Mappings `struts-config-cl.xml:1754-1760`. Form bean `:851-887`.

### 1.1 Screen shape — search + Refresh only, NO maintenance

`CL1I050frm.jsp:104-131` renders four search fields — รหัสธนาคาร (`bankCode`, maxlength 3), ชื่อธนาคาร (`bankName`, 100), รหัสสาขา (`bankBrCode`, 4), ชื่อสาขา (`bankBrName`, 100) — plus three buttons: **Refresh** (`CL1I050frm.jsp:106`, `submitForm('refresh')`), **ค้นหา** (`:127`), **ยกเลิก** (`:129`).

The grid is locked down in the form bean (`struts-config-cl.xml:873-877`):
`displayEditButton=false`, `displayAddButton=false`, `displayRemoveButton=false`, `disableClickRow=true`, `checkColumn=false`.
Columns (`:854-867`): รหัสธนาคาร | ชื่อธนาคาร | รหัสสาขา | ชื่อสาขา | **สถานะธนาคาร**.

### 1.2 CL1I050_1 (the add/edit popup) is dead code — unreachable AND gutted

Two independent proofs, the same test used for CL1I030/CL1I040 in step 3:

1. **Unreachable.** `grep -r prepareCL1I050_1 --include=*.jsp` over all of `nhaWEB/WebContent` returns **zero** JSP hits (only `struts-config-cl.xml:1759` declares the mapping). No screen in any module opens it; the grid cannot even be clicked (`disableClickRow=true`).
2. **Gutted.** Every EJB call in the popup is commented out and replaced by `null`:
   - `CL1I050_1Action.java:145` — `ClBankBean returnBean =null;// CLLocal.saveClBank(bean);` → `save()` always returns `null` → `returnBean.isCompleteFlag()` at `:50`, `:82`, `:111`, `:161`, `:190`, `:226`, `:254` throws **NPE**.
   - `CL1I050_1Action.java:76` and `:220` — `ClBankBean beanDB = null;//CLLocal.findByPrimaryClBank(bankCode);` then `beanDB.getLastDate()` at `:77`, `:221` → NPE in update mode.
   - `PrepareCL1I050_1Action.java:46-47` — same pattern, so even opening the popup in update mode NPEs before rendering.
   - `CL1I050Action.java:35-46` — the main Action's own `save()` is commented out too and returns `null`; its log line still says `"เข้าsave ใน CL1I030Action"` (copy-paste from CL1I030).

`CLCtrlLocal` has no `saveClBank` / `findByPrimaryClBank` at all — only `cl1I050SaveClBank` (`CLCtrlLocal.java:101`). So the bank master **cannot be maintained by hand anywhere in the system**; SAP is the sole author.

### 1.3 fwRefresh — `DELETE FROM CL_BANK` then re-insert from SAP (HEADLINE RISK)

`CL1I050Action.fwRefresh:74-91`:
```java
List dataBankSap = CallBapiZap.getDataBapiZapI004();
User user = (User)request.getSession().getAttribute(NHAConstant.USER_ID);
cLLocal.cl1I050SaveClBank(dataBankSap, user.getUserID());
List result = CLQueryUtils.cl1I050QueryClBank(null, null, null, null);
...
handleException(mapping, form, request, response, "", "ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว", null);
```
(Success text verbatim, including the typo "ดึก" for "ดึง".)

BAPI: `CallBapiZap.getDataBapiZapI004()` (`nhaEJB/ejbModule/bapiUtil/zap/CallBapiZap.java:139-206`) calls **BAPI_ZAP_I_004 "ข้อมูลธนาคาร"** with the single import `BANK_CTRY = "TH"` (`:143`) and returns the OUTPUT table rows (BANK_CODE, BANK_NAME, BRANCH_CODE, BRANCH_NAME, DELFLAG — `:186-190`). A SAP fault becomes `CallSapException` (`:157-165`) and propagates.

EJB: `CLCtrlBean.cl1I050SaveClBank:908-957`:
```java
try{                                   // :914
    conn = getXAConnection();
    st = conn.createStatement();
    String sql = "DELETE FROM Cl_BANK";
    st.executeUpdate(sql);             // :918  <-- whole table wiped first
} catch(SQLException ex){ throw new SQLException("ไม่สามารถลบได้"); }
finally{ closeConnection(st,conn); }   // :925  connection closed here...
...
for(int i = 0; i < dataBankSap.size(); i++){          // :931
    try{ obj = home.create(bankCode, branchCode); ... }
    catch(CreateException ex){
        messageStr = "[" + messageStr + "มีข้อมูลซ้ำ BankCode = " + ... + "]";   // :942
    }
}
if(messageStr.length() > 0){ throw new Exception(messageStr); }   // :945-947
...
finally{ closeConnection(st, conn); }  // :954  ...and closed a second time
```
Findings:
- **Empty / short SAP result wipes the table with no error at all.** If `dataBankSap` is empty (SAP returns nothing, or `outputList` is null-ish), the DELETE commits, the loop inserts nothing, no exception is thrown, and the user is told **"ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว"**. `CL_BANK` is now empty. This is catastrophic regardless of transaction semantics.
- **A duplicate-key failure also leaves the DELETE committed.** CLCtrl is CMT `Required` (§0.2); the method throws a plain checked `Exception` and never calls `setRollbackOnly()`, so per EJB semantics the transaction is not marked for rollback and the deleted rows are gone. Needs one runtime confirmation on the actual container → Open Question OQ-C1.
- The XA connection is closed at `:925` and again at `:954` (double close).
- `messageStr` is built as `"[" + messageStr + "…]"`, so N duplicates nest N brackets — the message is unreadable and it is shown to the user through `handleException(..., ex.getMessage(), ex)` (`CL1I050Action.java:88`).
- `DELETE FROM Cl_BANK` is written in mixed case; harmless in Oracle, but it is a bare `Statement`, not the entity bean.
- `obj.setDeleteFlag(outputRowBean.getDelflag())` (`:938`) — the cancel flag is SAP's, never NHA's.

### 1.4 Query and the `DELETE_FLAG` display

`CLQueryUtils.cl1I050QueryClBank:1935-1997`
`SELECT bank_code, bank_name, bank_br_code, bank_br_name, delete_flag FROM cl_bank WHERE 1=1 [+ 4 optional predicates] order by bank_name, bank_br_name`
(`bank_code` and `bank_br_code` exact, `bank_name` / `bank_br_name` `LIKE %x%` — `:1947-1958`).
- `:1985-1987` — `delete_flag = delete_flag != null ? "ยกเลิก" : "ปกติ"`. **The bean field carries the Thai display text, not the raw flag**, so any other consumer of `ClBankBean.deleteFlag` (e.g. OD, §0.1) receives "ยกเลิก"/"ปกติ", not `Y`/null.
- The query never filters cancelled branches: the grid shows them marked ยกเลิก, and OD's `get(0)` (§0.1) may pick one.
- `log.equals("sql" + sql)` at `:1974` — dead statement, meant to be `log.info`.

### 1.5 Tables

| table | operation | where |
|---|---|---|
| `CL_BANK` (bank_code, bank_br_code, bank_name, bank_br_name, delete_flag, user_id, last_date) | full DELETE + entity insert | `CLCtrlBean.java:917-944` |
| `CL_BANK` | SELECT | `CLQueryUtils.java:1945` |

Downstream readers of CL_BANK: LOV `bankLov` (`sqlLov.xml:736-744`, `select distinct BANK_CODE, BANK_NAME from CL_BANK`), LOV `bankBrLov` (`:756-764`, `select distinct BANK_BR_CODE, BANK_BR_NAME, BANK_CODE from CL_BANK`), `CLQueryUtils.queryBankAcc` (CL1I051), `PMQueryUtils1.java:102, 1730, 2470, 2759`, `PMQueryUtils.java:5397, 5466`, `ODQueryUtils.java:2105`.

---

## 2. CL1I051 — ข้อมูลบัญชีธนาคาร การเคหะ

Files: `CL1I051Action.java` (106), `PrepareCL1I051Action.java` (110), `CL1I051_1Action.java` (228), `PrepareCL1I051_1Action.java` (284); `CL1I051frm.jsp`, `CL1I051_1frm.jsp`. Mappings `struts-config-cl.xml:1896-1911`. Form beans `:1448-1512` / `:1514+`.
This is a **late-generation screen**: `NhaAction`, `FwBusinessService` file attachment, `UserTransaction`, `DatePicker`. Its target table belongs to module PM.

### 2.1 Search screen

Rendered fields (`CL1I051frm.jsp`, positions 86-131 of the file): รหัสธนาคาร (`bankCode` + LOV), ชื่อธนาคาร (`bankName`, readonly), รหัสสาขา (`bankBrCode` + LOV), ชื่อสาขา (`bankBrName`, readonly), เลขที่บัญชีธนาคาร (`bankAccId` + LOV), ชื่อบัญชีธนาคาร (`billName`, readonly). Buttons ค้นหา / ยกเลิก. LOV guard `:44` `alert("กรุณาใส่ข้อมูลธนาคารก่อน")`, `:55` `alert("กรุณาใส่  ข้อมูลธนาคาร และข้อมูลสาขาก่อน")` (double space verbatim). Row click → `CL1I051Action.clickRow:44-47` → `prepareCL1I051_1.do?mode=update&row=n`; เพิ่ม → `fwAddRow` → forward `add` → `prepareCL1I051_1.do?mode=add` (`struts-config-cl.xml:1902`). `displayRemoveButton=false` (`:1489`) → **no delete**; cancelling an account = setting สถานะ = 2.

Grid columns (`:1451-1479`): ธนาคาร | สาขา | เลขที่บัญชี | ชื่อบัญชี | House_Bank/Vendor | หน่วยงานขอเปิดบัญชี | เลขที่เอกสารขอเปิดบัญชี | วันที่ขอเปิดบัญชี | สถานะ.

**Dead search parameters.** `CL1I051Action.fwQuery:70-98` reads eight parameters — `bankCode`, `bankBrCode`, `bankAccId`, `purposeType`, `acceptDateSt`, `closeDateSt`, `acceptDateEn`, `closeDateEn` — but the JSP renders **none** of `purposeType` or the four date pickers, and `CLQueryUtils.queryBankAcc` builds predicates for only the first four (`:3916-3929`), silently ignoring the four date arguments in its signature. Net effect: the four `DatePicker` form properties (`struts-config-cl.xml:1507-1510`) and `purposeType` are dead form state; a date-range search cannot be requested and would not work if it could.

### 2.2 Query — `queryBankAcc` (`CLQueryUtils.java:3892-4001`)

Self-joins `PM_MAPPING_BANK` twice: `a` = rows with `DR_CR='S'`, `a1` = rows with `DR_CR='H'`, matched on `ACC_CODE` (`:3909-3911`). Outer-joins `CL_BANK b`, `CL_BUSINESS_PLACE d` (หน่วยงานขอเปิดบัญชี), `CL_BUSINESS_PLACE e` (หน่วยงานดูแลบัญชี), `PM_PURPOSE_ACC_OPEN f` (`:3910-3913`).

Decodes (verbatim):
- `BANK_TYPE`: `'S'`→ออมทรัพย์, `'C'`→กระแสรายวัน, `'T'`→ฝากประจำ (`:3903`)
- `STATUS`: `'0'`→ไม่รับรู้, `'1'`→ใช้งาน, `'2'`→ยกเลิก, else `''` (`:3907`)
- `ACCEPT_DATE` / `CLOSE_DATE` are stored as `YYYYMMDD` **CE strings**; the display column adds 543 (`:3905-3906`).

**`CL_ACCOUNT` is joined with no join predicate** (`:3910` lists `cl_account c` in the FROM list; `c` appears only inside the filter at `:3914`):
```sql
and case when a.status = '0'
         then case when a.ACC_CODE = c.ACC_CODE then 0 else 1 end
         else 1 end = 1
```
The intent is "hide status=0 accounts whose GL code already exists in CL_ACCOUNT". Because `c` is a cross join, such a row still survives via every *other* `CL_ACCOUNT` row and the trailing `GROUP BY` (`:3933-3936`) collapses the duplicates — **so the filter is defeated unless `CL_ACCOUNT` has exactly one row**. The cross join + GROUP BY over `PM_MAPPING_BANK` × `CL_ACCOUNT` is also the query's performance risk. → OQ-C2.

### 2.3 Detail form — fields and validations

Labels verbatim (`CL1I051_1frm.jsp:324-411`, add-mode block; `:420-505` repeats them readonly for update mode):
ธนาคาร* (`bankCode` + LOV `bankLov`) · สาขา* (`bankBrCode` + LOV `bankBrLov`) · ประเภทบัญชี* (`bankType`) · เลขที่บัญชี* (`bankAccId`, numeric, maxlength 10) · House_Bank/Vendor (`houseBank`, readonly, system-generated) · รหัสบัญชี GL* (`accCode`, numeric, maxlength 10) · ชื่อบัญชี* (`description`, 100) · ข้อความแสดงบัญชี* (`billName`, 100) · หน่วยงานขอเปิดบัญชี* (`unitRequest` + LOV `businessPlaceLov`) · เลขที่อนุมัติ* (`acceptDocNo`) · วันที่อนุมัติ* (`acceptDate`) · หน่วยงานดูแลบัญชี* (`unitOwner` + LOV `businessPlaceLov`) · วัตถุประสงค์การเปิดบัญชี* (`purposeType` + LOV `bankPurposeLov` → `select PURPOSE_TYPE, PURPOSE_TYPE_NAME from PM_PURPOSE_ACC_OPEN`, `sqlLov.xml:2114-2121`) · วงเงินสดย่อย (`creditLimit`) · สถานะบัญชี* (`statusD`) · เลขที่ขอยกเลิกบัญชี / วันที่ขอยกเลิก (`closeDocNo`, `closeDate`) · สาเหตุไม่รับรู้ (`reasonStatus0`) · แนบไฟล์ PDF.

Client validation `checkCommitForm(action)` (`CL1I051_1frm.jsp:123-207`), alerts verbatim in source order:
`กรุณาระบุ ธนาคาร ` · `กรุณาระบุ สาขาธนาคาร ` · `กรุณาระบุ ประเภทบัญชี` · `กรุณาระบุ เลขที่บัญชี ` · `กรุณาระบุ รหัสบัญชี GL` · `กรุณาระบุ ชื่อบัญชี ` · `กรุณาระบุ ขัอความแสดงบัญชี` (typo "ขัอความ" verbatim) · `กรุณาระบุ หน่วยงานขอเปิดบัญชี ` · `กรุณาระบุ เลขที่อนุมัติ ` · `กรุณาระบุ วันทีอนุมัติ ` (typo "วันที" verbatim) · `กรุณาระบุ สถานะบัญชี ` · `กรุณาระบุ เลขที่ขอยกเลิกบัญชี ` · `กรุณาระบุ วันทีขอยกเลิก` · `กรุณาระบุ สาเหตุไม่รับรู้ ` · `กรุณาระบุ หน่วยงานดูแลบัญชี` · `กรุณาระบุ วัตถุประสงค์การเปิดบัญชี ` · `กรุณาระบุ วงเงินสดย่อย `.
File upload: `โปรด Upload File ประเภท .pdf เท่านั้น` (`:230`).

Three defects in that one function:
1. `:156` tests `accCode` but **`accCode` is never declared** (`:125-141` declares every other variable). In a strict/modern engine this throws `ReferenceError` and the save button does nothing; in legacy IE the bare name resolves to the *input element*, so `accCode == ''` is false and the รหัสบัญชี GL check never fires. Either way the check does not work.
2. `:136` `var unitOwner = actionForm.webuiacceptDate.value;` — copy-paste; the "หน่วยงานดูแลบัญชี" check at `:190` actually tests วันที่อนุมัติ.
3. The whole chain is `else if`, so the branches are mutually exclusive: with `statusD=='2'` the purposeType / unitOwner / creditLimit checks never run; with `purposeType=='99'` or `'88'` the unitOwner, purposeTypeName and creditLimit checks never run. Only `purposeType=='31'` reaches the วงเงินสดย่อย check, and only when status ≠ 2 and purpose ∉ {99, 88} and unitOwner (i.e. acceptDate) and purposeTypeName are non-empty.

Note `'88'` appears **only** in the JSP (`:185`); the server knows only `'99'` and `'31'`.

### 2.4 Save (`CL1I051_1Action.fwSave:62-162`)

Order of operations:
1. Attachment is mandatory — `getMultipleFile` returns null when no PDF is posted → `alertMessage(request, "กรุณา Upload File ก่อนบันทึกข้อมูล")` and return (`:91-95`). **This fires on every edit as well**, so an existing account cannot be re-saved without re-attaching a file — and re-attaching hits rule 2:
2. One file only — `CLQueryUtils.checkMappingBankId(accCode)` → `getPdfListById` → if any FW file already references this `PM_MAPPING_BANK` id: `alertMessage(request, "กรุณาลบไฟล์เดิมก่อน แนบได้ครั้งละ 1 ไฟล์เท่านั้น ")` and return (`:106-110`). Deleting is done inline by the AJAX `deleteImage` action (`:187-214`, `button1=deleteImage`, JSON `{"result":true}` / `เกิดข้อผิดพลาด ไม่สามารถลบรูปภาพได้`).
3. `purposeType=='31'` → `creditLimit` must be non-empty, else `alertMessage(request, "กรุณาระบุวงเงินสดย่อย")` (`:121-128`). This is the only server-side field validation.
4. Id generation for new accounts (`:136-148`, only when `checkMappingBankId` found nothing):
   - `MAPPING_BANK_ID` = `CLQueryUtils.clMaxMappingBankId()` = `select max(decode(mapping_Bank_Id,'',0,mapping_Bank_Id)) + 1 from pm_mapping_bank` (`:4146-4147`) — max+1, no sequence, **race-prone**.
   - non-99 purpose → `HOUSE_BANK` = `clMaxHouseBank(bankCode, bankType)` = `select to_char(max(house_bank)+1,'00000') from pm_mapping_bank where bank_code=? and bank_type=?` (`:4065-4066`).
   - purpose 99 → `MAPPING_ID` = `clMaxMappingBank99()` = `select 'N'||trim(to_char(max(to_number(substr(mapping_id,2,5))+1),'0000')) from pm_mapping_bank where mapping_id like 'N%'` (`:4107-4108`) — takes 5 digits but formats 4; `N10000` would come back mis-formatted.
5. `CLQueryUtils.saveMappingBankBean(beanCl, multipleFile)` (`:150`).
6. `:154-157` catch → `handleException(..., "เกิดข้อผิดพลาดในการบันทึกข้อมูล", ex)`, then `:158` unconditionally `alertMessage(request, "บันทึกข้อมูลเรียบร้อยแล้ว")` — the same "reported successful even when it failed" pattern as CL1I021 / CL1I022 (step 3 §0.4). Whether the two `alertMessage` calls stack or the second overwrites the first is FWAction behaviour and was not verified.

**Bug at `:139`** — `if(!STRING_NUMBER_0.equals(bean.getStatus()) && !"99".equals(purposeType))`: `bean` is the throwaway `new ClBankBean()` created at `:67` and never populated; the populated bean is `beanCl`. `bean.getStatus()` is always null, so the guard is always true and a `HOUSE_BANK` number is consumed even for accounts saved with สถานะ = 0 (ไม่รับรู้).

### 2.5 Write path — the only CL screen with a real rollback

`CLQueryUtils.saveMappingBankBean:4174-4253`: `getDSConnection()` + `setAutoCommit(false)` + a JTA `UserTransaction` from `NhaAction.getUserTransaction()`, `con.commit()` + `tran.commit()` on success (`:4231-4232`), `con.rollback()` + guarded `tran.rollback()` on failure (`:4237-4246`, warn text `ทำการ Rollback user transaction ไม่สำเร็จ **** กรุณาตรวจสอบกับผู้ดูแลระบบ`).

Branching (`:4184-4202`):
- account already exists (`checkMappingBankId != null`) → `UpdatePmMappingBank(bean,'S',con)` + `UpdatePmMappingBank(bean,'H',con)`
- new + purpose ≠ 99 → `InsertClAccount` then `InsertPmMappingBank('S')` + `InsertPmMappingBank('H')`
- new + purpose = 99 → `InsertPmMappingBank('S')` only, **no** `CL_ACCOUNT` row

Then the PDF is uploaded through `FwBusinessService.upload(con, upload, ...)` with `sysCode="CL"`, `referenceName="PM_MAPPING_BANK"`, `referenceId=bean.getMappingBankId()` (`:4204-4230`).

`InsertPmMappingBank:4255-4306` — literal values in the VALUES list (`:4265`):
`BP_CODE='Y'`, `BP_CODE_OWNER='Y'`, `PAY_AMOUNT='Y'`, `SW_BANK='Y'`, `SORT_ID='0'`, `LAST_DATE=SYSDATE`.
`MAPPING_ID` is **hardcoded**: `'I9991'` for the `S` row and `'I9992'` for the `H` row (`:4269-4277`), except purpose 99 which uses the generated `N####`. Every non-99 account therefore shares the same `MAPPING_ID`. → OQ-C3 (PM's own rows carry real BP codes and mapping ids in these columns; what these constants mean to PM's queries must be confirmed in step 7).

`InsertClAccount:4308-4331` — `INSERT INTO CL_ACCOUNT (ACC_CODE, ACC_NAME, USER_ID, LAST_DATE, VAT_CAL, ACC_LONG_NAME) VALUES (?,?,?,SYSDATE,'',?)` with `ACC_NAME = billName` and `ACC_LONG_NAME = billName`. The field the user labels ชื่อบัญชี (`description`) never reaches `CL_ACCOUNT`; `VAT_CAL` is written as empty string.

`UpdatePmMappingBank:4332-4368` — `WHERE ACC_CODE = ? AND DR_CR = ?`, and the SET list covers only
`BILL_NAME, DESCRIPTION, BANK_ACC_ID, ACCEPT_DOC_NO, ACCEPT_DATE, UNIT_OWNER, BANK_TYPE, PURPOSE_TYPE, CLOSE_DOC_NO, CLOSE_DATE, STATUS, USER_ID, LAST_DATE, REASON_STATUS_0`.
**Not updatable after creation:** `BANK_CODE`, `BANK_BR_CODE`, `HOUSE_BANK`, `UNIT_REQUEST`, `CREDIT_LIMIT`, `MAPPING_BANK_ID`, `MAPPING_ID`. Changing ธนาคาร / สาขา / หน่วยงานขอเปิดบัญชี / วงเงินสดย่อย in edit mode is accepted by the UI, validated by the UI, and then silently discarded — including `CREDIT_LIMIT`, which `fwSave:121-128` explicitly validates. `CL_ACCOUNT` is likewise never updated. → headline usability defect.

### 2.6 Tables

| table | op | evidence |
|---|---|---|
| `PM_MAPPING_BANK` (PM-owned) | INSERT ×2 (S/H) / UPDATE ×2 / SELECT | `CLQueryUtils.java:4261, 4338, 3909` |
| `CL_ACCOUNT` | INSERT only (never updated, never deleted) | `CLQueryUtils.java:4314` |
| `CL_BANK` | read (bank/branch names) | `CLQueryUtils.java:3910` |
| `CL_BUSINESS_PLACE` | read ×2 (request unit, owner unit) | `CLQueryUtils.java:3910` |
| `PM_PURPOSE_ACC_OPEN` | read (LOV + name) | `CLQueryUtils.java:3910`, `sqlLov.xml:2114` |
| `FW_FILE` via `FwBusinessService` | upload / query / delete, `referenceName='PM_MAPPING_BANK'` | `CL1I051_1Action.java:177, 193`, `CLQueryUtils.java:4225` |

Consumers of what CL1I051 writes (evidence for step 7): `PMQueryUtils1.java:67, 102, 1695, 1730, 2470, 2759` (pm_bill / pm_bill_pay / pm_daily_payin joins), `PMQueryUtils2.java:436, 542`, `PMQueryUtils.java:5397, 5466` (BNK_CONFIG), `ODQueryUtils.java:1168`, LOVs `sqlLov.xml:1234, 1868, 2099, 2107, 2831`.

---

## 3. CL1I060 — สาขาธนาคาร (menu-commented)

Files: `CL1I060Action.java` (123), `PrepareCL1I060Action.java` (60), `CL1I060_1Action.java` (292), `PrepareCL1I060_1Action.java` (73); `CL1I060.jsp`, `CL1I060frm.jsp`, `CL1I060_1.jsp`, `CL1I060_1frm.jsp`. Mappings `struts-config-cl.xml:1761-1767`. Form bean `:889-916`.

### 3.1 A THIRD classification of menu-commented screen

Step 3 established two outcomes for the dead/alive test (reachability grep + EJB write-path check): CL0I030 = live (opened as a popup by nine other-module JSPs) and CL1I030/CL1I040 = genuinely dead (unreachable **and** their EJB save gutted). CL1I060 is a third case:

- **Code fully alive.** `CLCtrlBean.saveClBankBr:978-1020` implements all three branches — `I` → `home.create(bankBrCode, bankCode)`, `U` → `findByPrimaryKey`, `D` → `findByPrimaryKey` + **`obj.remove()`** (`:1008`, a real physical delete) — and `findByPrimaryClBankBr:959-976` is live. `CL1I060_1Action.java:146` calls `CLLocal.saveClBankBr(bean)` for real; `PrepareCL1I060_1Action.java:47` calls `findByPrimaryClBankBr` for real. Nothing is commented out. Optimistic locking on `LAST_DATE` works end to end (`PrepareCL1I060_1Action.java:51-52` → `checkLastupdEdit=false`).
- **Entrance closed.** `cl_menu.xml:166-168` is inside `<!--attribute> … </attribute-->`, and `grep -r prepareCL1I060 --include=*.jsp` matches only `CL1I060frm.jsp` (its own popup links at `:168` and `:185`). No other module opens it.
- **Its table is orphaned.** `CL_BANK_BR` appears only in CL1I060's own Action / QueryUtils / EJB / entity classes plus the deployment descriptors. The LOV named `bankBrLov` — the one CT3I100_1_1 / _1_11 / _1_19 use (`PrepareCT3I100_1_1Action.java:61`) and the one CL1I051 uses — reads **`CL_BANK`**, not `CL_BANK_BR` (`sqlLov.xml:756-764`, despite the `<!-- CL_BR_BANK -->` comment above it).

Reading: once BAPI_ZAP_I_004 began delivering bank **and branch** together into `CL_BANK` (§1.3), the hand-maintained branch table became redundant and the menu entry was closed. `CL_BANK_BR` is a data-migration item, not a functional one. → OQ-C4 (confirm the table is empty / stale in production before dropping it).

### 3.2 Behaviour, for completeness

- Search `fwQuery:74-101` → `CLQueryUtils.queryClBankBr(bankCode, bankBrCode, bankBrName)` = `select * from CL_BANK_BR where 1=1 [+ EJBUtils.setStringStatement per field] order by BANK_BR_CODE` (`CLQueryUtils.java:2019-2026`). Empty result → `rb.getString("00007")`.
  **Bug at `CL1I060Action.java:86`**: `queryClBankBr(bankCode, bankBrCode, bankBrCode)` — `bankBrCode` is passed as both the code and the name argument, so a branch-code search additionally requires the *name* to match that code, and the ชื่อสาขาธนาคาร search box is never used.
- Grid columns (`struts-config-cl.xml:892-898`): รหัสธนาคาร | รหัสสาขาธนาคาร | ชื่อสาขาธนาคาร; `displayAddButton=true`, `displayRemoveButton=true` (`:906-907`).
- Delete `fwDelete:32-59` — checked rows → `saveFlag='D'` → `saveClBankBr` → physical `obj.remove()`; success message `rb.getString("00002")`, failure → `Utility.setErrorPage(request, "00002", ...)`.
- Popup alerts verbatim (`CL1I060_1frm.jsp`): `:26` `ข้อมูลรหัสสาขาธนาคารซ้ำ กรุณาตรวจสอบ` (rendered server-side via `out.println` when mode=aerror), `:38` `กรุณาระบุข้อมูลรหัสธนาคาร`, `:41` `กรุณาระบุข้อมูลรหัสสาขาธนาคาร`, `:44` `กรุณาระบุข้อมูลชื่อสาขาธนาคาร`. Main screen `CL1I060frm.jsp:178` `alert(ThI002)` (no row selected). `bankCode` maxlength 3, `bankBrCode` maxlength 3, `bankBrName` maxlength 100; both key fields `disabled` in update mode (`:222, 232`).
- Error codes used: `00002` delete, `00003` add, `00004` update, `00006` duplicate, `00007` not found, `00001` prepare — all through `Utility.setErrorPage` → `error.properties`.
- `PrepareCL1I060Action.java:13-49` — a 37-line commented block of ENV0I010 LOV boilerplate (copy-paste leftover, no business meaning). `:54` `table.setPageSize(1)` while the form bean declares 15.

---

## 4. CL2I010 — กำหนดช่องรับชำระที่ counter (+_1, _2)

Files: `CL2I010Action.java` (158), `PrepareCL2I010Action.java` (64), `CL2I010_1Action.java` (144), `PrepareCL2I010_1Action.java` (165), `CL2I010_2Action.java` (123), `PrepareCL2I010_2Action.java` (68). Mappings `struts-config-cl.xml:1798-1823`. Form beans `:954-1001` (main, `_1`), `:1002+` (`_2`).

Purpose: register which **PC (by MAC address)** is which **ช่องรับชำระ (counter_channel)** at which **หน่วยงาน (bp_code)**.

### 4.1 Main screen

Search: หน่วยงาน (`bpCode` + LOV `lovPM5I040businessPlace` → `businessPlacePM5I040Lov`, `PrepareCL2I010Action.java:31`) and a six-box MAC address (`mac1`..`mac6`). `fwQuery:50-85` concatenates the six boxes with `-` only when `mac1` is non-empty (`CL2I010Action.java:57-62`).
Client guard `checkBeforeSubmit()` (`CL2I010frm.jsp:74-133`): all six empty → search; some but not all → `กรุณาระบุ "Mac Address" ให้ครบถ้วน`; non-alphanumeric → `กรุณาระบุ"กรุณาระบุ 0-9 หรือ A-Z เท่านั้น"` (double "กรุณาระบุ" verbatim).
No rows → `handleException(..., "00007", null, null)` → text from **CL_MESSAGE** (step 3 §0.1).
Grid columns (`struts-config-cl.xml:957-963`): หน่วยงาน | ช่อง | Mac Address.

Row/button wiring (`CL2I010frm.jsp:226-266`):
- ปุ่มเพิ่ม with empty `bpCode` → `prepareCL2I010_1.do?mode=**add**` (unit chosen inside the popup)
- ปุ่มเพิ่ม with a `bpCode` already searched → `prepareCL2I010_1.do?mode=**edit**&bpCode=…&bpName=…` (unit fixed, next channel number pre-filled)
- click a row → `prepareCL2I010_1.do?mode=**update**&row=n`
- ปุ่มลบ → `confirm(ThW004)` then `submitForm('delete')`; nothing checked → `alert(ThE018)`

**`mode='edit'` is not an edit** — both `add` and `edit` INSERT (`CLCtrlBean.CL2I010save:1926`). Only `update` updates.

### 4.2 Detail popup CL2I010_1

Fields (`CL2I010_1frm.jsp:114-165`): หน่วยงาน* (`bpCode` editable only in mode=add), ช่องที่* (`counterChannel`, editable in add/edit, readonly in update), Mac Address* (six 2-char boxes, forced uppercase via `upperCase()` `:282`, auto-tab).
Prefill in mode `edit` (`PrepareCL2I010_1Action.java:145`): `counterChannel = CLQueryUtils.CL2I010QueryGetMaxCounterChannel(bpCode)` = `select max(counter_channel)+1 … where bp_code=?` (`CLQueryUtils.java:1135-1151`).
Mode `update` (`:72-88`) splits the stored `MAC_ADDRESS` by fixed offsets `(0,2)(3,5)(6,8)(9,11)(12,14)(15)` — any stored value not exactly 17 chars throws (caught and logged at `:90-92`, leaving the popup blank).
Client validation `checkNullBeforeSubmit('save')` (`:200-246`): `กรุณาระบุ "หน่วยงาน" ` → `กรุณาระบุ "ช่องที่" ` → six × `กรุณาระบุ "Mac Address" ให้ครบถ้วน` → alphanumeric check → `กรุณาระบุ"กรุณาระบุ 0-9 หรือ A-Z เท่านั้น"`. `checkCounterChannel()` (`:248-263`): non-numeric → `กรณุาระบุตัวเลข` (typo "กรณุ" verbatim), channel entered before หน่วยงาน → `กรุณาระบุ "หน่วยงาน" ก่อน `.

Server checks in `CL2I010_1Action.fwSave:51-103`:
```java
if(FORWARD_ADD.equals(mode) || "edit".equals(mode)){
    checkCounterChannel = CLQueryUtils.CL2I010QueryCheckCounterChannel(bpCode, counterChannel);   // :65
}
checkMacAddress = CLQueryUtils.CL2I010QueryCheckMacAddress(bpCode, macAddress);                    // :69
```
Messages (`:88-92`): `มีข้อมูล ช่องบริการ และ Mac Address นี้อยู่แล้ว` / `มีข้อมูล ช่องบริการ นี้อยู่แล้ว` / `มีข้อมูล Mac Address นี้อยู่แล้ว`. Success → `handleException(..., "00001", ...)` for add, `"00003"` for update (CL_MESSAGE texts).

**Update mode can never be saved with an unchanged MAC.** The counter-channel check is skipped for `update` (`:63`), but the MAC check always runs (`:69`) and — because the `bp_code` predicate is commented out (§4.3) — it matches the row's *own* MAC. So editing a counter and pressing บันทึก without changing the MAC always returns `มีข้อมูล Mac Address นี้อยู่แล้ว`; only a MAC that exists nowhere in the table can be saved. Reassigning an existing MAC from one counter to another is impossible from the UI.

### 4.3 COMMENTED_OUT_LOGIC — MAC uniqueness was widened from per-หน่วยงาน to system-wide

`CLQueryUtils.CL2I010QueryCheckMacAddress:1227-1271`:
```java
//sql.append(" where bp.BP_CODE = ? and cpc.MAC_ADDRESS = ? ");   // :1241
sql.append(" where cpc.MAC_ADDRESS = ? ");                        // :1242
...
//pst.setString(1, bpCode);                                       // :1249
pst.setString(1, macAddress);
```
No date or author on the remark. Business consequence: one PC cannot be registered as a counter at two หน่วยงาน, and the `bpCode` argument the caller passes is dead. It is also the mechanism behind the update-mode lock in §4.2.

Other commented-out items in this screen:
- `CL2I010frm.jsp:230-251` — two labelled versions of the เพิ่ม button. **Version 1.0 is live** (open the input popup, choose the unit inside it); **Version 2.0 is commented out** (open the virtual-LOV popup `prepareCL2I010_2.do` first, then the input popup). Remark verbatim: `ข้างล่างนี้เป็น version ที่ถูกเปลี่ยนแปลงการทำงาน ซึ่งลักษณะการทำงานจะเป็น ดังนี้ / เมื่อกดปุ่มเพิ่มจะเปิดหน้าเสมือนของ LOV แบบ Auto แล้วจะ open หน้า input ขึ้นมา`.
- `CL2I010_1frm.jsp:271-278` — the inverse choice inside the popup: **Version 1.0 (standard `callLov('lovPM5I040businessPlace', …)`) is commented out and Version 2.0 (`openDGDialog('nha/cl/prepareCL2I010_2.do?…')`) is live**. So the main screen uses the standard LOV and the popup uses the CL2I010_2 "virtual LOV" — the two halves of the same toggle were left on opposite settings.
- `CL2I010frm.jsp:24-30` — auto-open of the add popup when `checkFlag` is true, commented out; `PrepareCL2I010Action.java:60` still sets `checkFlag=false` and `CL2I010_2` still sets it to `true` (`PrepareCL2I010_2Action.java:52`, `CL2I010_2Action.java:90`) — dead session state.
- `CL2I010_1frm.jsp:65-87` — an earlier `validateForm()` doing the same alphanumeric MAC check, superseded by `checkNullBeforeSubmit`.
- `CL2I010frm.jsp:103-131` — an earlier per-box null-check chain, superseded.

### 4.4 CL2I010_2 — virtual LOV for หน่วยงาน

`PrepareCL2I010_2Action` opens with `bpCode` from the caller: empty → clear the grid and show the search box; non-empty → `CL2I010QueryForGetBpName(bpCode)` (`CLQueryUtils.java:1282-1333`, `SELECT BP_CODE, BP_NAME FROM CL_BUSINESS_PLACE WHERE BP_CODE like %?% ORDER BY BP_CODE`), push the single result into session (`CL2I010BpCode` / `CL2I010BpName`) and forward `back` → `openerReloadAndClosePopupRefresh.jsp?programID=CL2I010` (`struts-config-cl.xml:1817`). No hit → `handleException(..., "00007", ...)`.
`fwOk:52-96` takes the checked row (or the clicked row) and additionally stores `CL2I010CounterChannel = max+1`. Grid columns `รหัสหน่วยงาน | ชื่อหน่วยงาน` (`struts-config-cl.xml:1005-1008`), `multiCheck=false`.
Note `editRowClass` for this grid is `nha.pm.bean.CL2I010Bean` (`:1012`) while the beans actually pushed are `nha.cl.bean.CL2I010Bean` — a stale descriptor value that survives only because the table is populated programmatically.

### 4.5 Persistence

`CLCtrlBean.CL2I010save:1918-1956` — entity `ClCounterPaymentChannel`:
- `add` / `edit` → `home.create(bpCode, new BigDecimal(counterChannel), macAddress)` + userId + lastDate
- `update` → `findByPrimaryKey(new ClCounterPaymentChannelPK(bpCode, counterChannel))` then `setMacAddress(...)`

The entity PK is **(BP_CODE, COUNTER_CHANNEL)** — `MAC_ADDRESS` is a plain column, so uniqueness of the MAC exists only as the application check of §4.3.

`CLCtrlBean.CL2I010DeleteTable:1858-1909`:
```java
for(int i = 0; i < bpCode.length; i++){
    ... select distinct BP_CODE, COUNTER_CHANNEL, MAC_ADDRESS from CL_COUNTER_PAYMENT_CHANNEL
        where BP_CODE=? and COUNTER_CHANNEL=? and MAC_ADDRESS=?
    conn = getDSConnection();          // :1877  new connection every iteration
    ...
    if(rs.next()){ checkFlag = true; break; }     // :1885-1888
}
if(!checkFlag){ return false; }
else { for(...) home.remove(new ClCounterPaymentChannelPK(bpCode[i], counterChannel[i])); }  // :1897-1899
```
Findings:
- The existence check **breaks after the first hit** and then deletes **all** checked rows unverified.
- `conn` is reassigned inside the loop; `finally` closes only the last one → connection leak of N−1 (masked in practice by the early `break`).
- `pst.executeQuery()` is executed twice (`:1882-1883`) — a wasted round trip and a leaked ResultSet. The same double-execute appears in `CLQueryUtils.java:1090-1091, 1146-1147, 1197-1198, 1251-1252`.
- Any exception → `return false` → `handleException(..., "ไม่สามารถลบข้อมูลได้", null)` while entity removes may already have been issued.
- Deletion is **physical** — there is no delete flag on this table.

`CLQueryUtils.CL2I010QueryTable:1049-1116` — `select bp.BP_CODE, bp.BP_NAME, cpc.COUNTER_CHANNEL, cpc.MAC_ADDRESS from CL_COUNTER_PAYMENT_CHANNEL cpc inner join CL_BUSINESS_PLACE bp on cpc.BP_CODE = bp.BP_CODE [where bp.BP_CODE = ?][and cpc.MAC_ADDRESS = ?] order by bp.BP_CODE, cpc.COUNTER_CHANNEL`. String concatenation leaves `= ?and cpc.MAC_ADDRESS` with no separating space when a MAC is searched without a หน่วยงาน — noted as a **risk, not a confirmed failure** (the driver's tokenizer may accept it); worth one runtime check.

### 4.6 Cross-module consequence (the reason this screen exists)

`CL_COUNTER_PAYMENT_CHANNEL` is read by ten PM cashier screens: `PM2I010Action.java`, `PM2I011Action.java`, `PM2I020Action.java`, `PM2I060Action.java`, `PM2I060NEWAction.java`, `PM2I070Action.java`, `PM2I080Action.java`, `PM2I110Action.java`, `PM5I010Action.java`, `PM5I020Action.java`.

Representative path, `PM2I010Action.checkMacAddress:1099-1171`:
```java
String bpCode = nhaUser.getOrg().getBpCode();            // :1105 unit of the logged-in user
macAddress = macAddress.substring(0, macAddress.length() - 2).toUpperCase();   // :1115-1116
" SELECT counter_channel STR FROM CL_COUNTER_PAYMENT_CHANNEL WHERE BP_CODE='"+bpCode+"' AND MAC_ADDRESS='"+macAddress+"' "
if(counterChannelFromDB == null){
    request.setAttribute("checkMacAddressMessage",
        "ไม่สามารถใช้งานโปรแกรมรับชำระ เนื่องจากยังไม่กำหนดช่องรับชำระ ถ้ามีข้อสงสัย กรุณาติดต่อผู้ดูแลระบบงาน");   // :1137-1138
} else {
    session.setAttribute(SESSION_COUNTER, counterChannelFromDB);
    String[] str = PMQueryUtils.pmQryCurrentBill(bpCode, counterChannelFromDB);   // :1144 receipt no. range
}
```
So: **no CL2I010 row → that PC cannot run the รับชำระ program at all**, and the counter number CL2I010 assigns is what PM uses to pick the receipt-number range from `PM_FEBILL`. The lookup uses the MAC **minus its last two characters**, uppercased, and the `BP_CODE` of the *logged-in user's org* — not the one shown on the CL2I010 screen. The message above is the prerequisite entry for the user doc.

---

## 5. Summary tables

### 5.1 Screen → tables → consumers

| screen | writes | reads | who consumes the result |
|---|---|---|---|
| CL1I050 | `CL_BANK` (full DELETE + insert from SAP BAPI_ZAP_I_004) | `CL_BANK` | LOV `bankLov`/`bankBrLov`; CL1I051; PM payin/bill queries; OD bank import (`ODQueryUtils.java:2105`) |
| CL1I051 | `PM_MAPPING_BANK` (S+H pair), `CL_ACCOUNT` (insert only), `FW_FILE` | `PM_MAPPING_BANK`, `CL_BANK`, `CL_ACCOUNT`, `CL_BUSINESS_PLACE`, `PM_PURPOSE_ACC_OPEN` | PM bill / daily-payin / BNK_CONFIG queries, OD, five LOVs |
| CL1I060 (menu-commented) | `CL_BANK_BR` (I/U/physical D) | `CL_BANK_BR` | **nobody** — `bankBrLov` reads `CL_BANK` |
| CL2I010 | `CL_COUNTER_PAYMENT_CHANNEL` (create / update MAC / physical delete) | `CL_COUNTER_PAYMENT_CHANNEL`, `CL_BUSINESS_PLACE` | 10 PM cashier screens; gates the whole รับชำระ program |

### 5.2 Code tables (verbatim)

| column | value | meaning | source |
|---|---|---|---|
| `PM_MAPPING_BANK.BANK_TYPE` | `S` / `C` / `T` | ออมทรัพย์ / กระแสรายวัน / ฝากประจำ | `CLQueryUtils.java:3903` |
| `PM_MAPPING_BANK.STATUS` | `0` / `1` / `2` | ไม่รับรู้ / ใช้งาน / ยกเลิก | `CLQueryUtils.java:3907` |
| `PM_MAPPING_BANK.DR_CR` | `S` / `H` | บัญชีหลัก / House bank (paired rows, same ACC_CODE) | `CLQueryUtils.java:3909, 4187-4199` |
| `PM_MAPPING_BANK.MAPPING_ID` | `I9991` / `I9992` / `N####` | hardcoded S row / hardcoded H row / generated for purpose 99 | `CLQueryUtils.java:4269-4277, 4107` |
| `PURPOSE_TYPE` | `31` | ต้องระบุวงเงินสดย่อย | `CL1I051_1Action.java:121`, `CL1I051_1frm.jsp:196` |
| `PURPOSE_TYPE` | `99` | no `CL_ACCOUNT` row, no House-bank row, `MAPPING_ID='N####'` | `CLQueryUtils.java:4192-4199` |
| `PURPOSE_TYPE` | `88` | requires สาเหตุไม่รับรู้ — **client-side only**, unknown to the server | `CL1I051_1frm.jsp:185` |
| `CL_BANK.DELETE_FLAG` | not null / null | displayed as ยกเลิก / ปกติ (value comes from SAP `DELFLAG`) | `CLQueryUtils.java:1986`, `CLCtrlBean.java:938` |
| `CL2I010` mode | `add` / `edit` / `update` | insert (unit typed) / insert (unit fixed, channel = max+1) / update MAC only | `CLCtrlBean.java:1926-1947` |

### 5.3 Commented-out logic inventory (group C)

| # | what it did | remark / date | file:line | business consequence |
|---|---|---|---|---|
| C-1 | `saveClBank` — save a bank by hand | none | `CL1I050_1Action.java:145`, `:146`; `CL1I050Action.java:39-41` | bank master is SAP-only; the popup NPEs if ever reached |
| C-2 | `findByPrimaryClBank` — optimistic-lock read | none | `CL1I050_1Action.java:76, 220`; `PrepareCL1I050_1Action.java:46` | same; update mode cannot even render |
| C-3 | CL1I050_1 duplicate-error redirect variants | `/* change by ying */` | `CL1I050_1Action.java:57-59, 198-200` | cosmetic only |
| C-4 | ENV0I010 LOV boilerplate | none | `PrepareCL1I060Action.java:13-49` | none (copy-paste) |
| C-5 | MAC uniqueness scoped per หน่วยงาน | none | `CLQueryUtils.java:1241, 1249` | one PC = one counter system-wide; also blocks re-saving an unchanged row |
| C-6 | CL2I010 เพิ่ม button, "Version 2.0" (virtual LOV first) | `ข้างล่างนี้เป็น version ที่ถูกเปลี่ยนแปลงการทำงาน …` | `CL2I010frm.jsp:240-251` | main screen uses the standard LOV |
| C-7 | CL2I010_1 หน่วยงาน LOV, "Version 1.0" (standard `callLov`) | `เปิด LOV เพื่อหา BpCode กับ bpName` | `CL2I010_1frm.jsp:271-274` | popup uses the virtual LOV instead — opposite setting to C-6 |
| C-8 | auto-open of the add popup on `checkFlag` | none | `CL2I010frm.jsp:24-30` | `checkFlag` is now dead session state written in three places |
| C-9 | `validateForm()` MAC alphanumeric check | none | `CL2I010_1frm.jsp:65-87` | superseded by `checkNullBeforeSubmit` |
| C-10 | CL2I010 per-box MAC null-check chain | none | `CL2I010frm.jsp:103-131` | superseded |
| C-11 | `bpCode`/`bpName` from `CL2I010BpCode` session vs request | none | `PrepareCL2I010_1Action.java:34-35, 99-105, 129-135` | mode=add now always starts with an empty unit |
| C-12 | `if (beanCl == null \|\| bean.getProjCancelId() == null) throw …` | none | `CL1I051_1Action.java:151` | save result is never checked (pairs with the always-success alert) |

### 5.4 Open questions (group C)

- **OQ-C1** — CL1I050 Refresh: on the production container, does a `CreateException`-driven failure inside `cl1I050SaveClBank` roll back the preceding `DELETE FROM CL_BANK`? Code-level reading says no (checked exception, no `setRollbackOnly`). Needs one runtime test, because the failure mode is "bank master empty".
- **OQ-C2** — CL1I051 search: was the `CL_ACCOUNT` cross-join filter meant to hide status=0 accounts that already have a GL account? Confirm the intended rule, since the current SQL cannot implement it.
- **OQ-C3** — `PM_MAPPING_BANK` literals written by CL1I051 (`MAPPING_ID='I9991'/'I9992'`, `BP_CODE='Y'`, `BP_CODE_OWNER='Y'`, `PAY_AMOUNT='Y'`, `SW_BANK='Y'`, `SORT_ID='0'`): what do those columns mean to PM's own rows, and is sharing one `MAPPING_ID` across all non-99 accounts intentional?
- **OQ-C4** — `CL_BANK_BR`: is the table still populated in production, and can CL1I060 be dropped rather than migrated?
- **OQ-C5** — CL1I051 edit: is it accepted that ธนาคาร / สาขา / หน่วยงานขอเปิดบัญชี / วงเงินสดย่อย cannot be changed after creation (the UI validates them and the UPDATE ignores them)? If a correction is needed today, how is it done — direct DB fix?
- **OQ-C6** — CL1I051: is re-attaching a PDF on **every** save the intended rule (an account cannot be edited without deleting and re-uploading the document)?
- **OQ-C7** — `PURPOSE_TYPE='88'` is validated by the JSP but unknown to the server; is it a live purpose code? Needs the `PM_PURPOSE_ACC_OPEN` dump.
- **OQ-C8** — CL2I010: what supplies the MAC address to the browser (ActiveX / applet / signed control), and why does PM trim the last two characters (`PM2I010Action.java:1115`)? The migrated screen needs the same normalisation or every existing row breaks.
- **OQ-C9** — CL2I010: is the system-wide MAC uniqueness (C-5) still wanted, given it makes editing a counter impossible without changing the MAC?
- **OQ-C10** — CL1I050/CL1I051 `ACCEPT_DATE`/`CLOSE_DATE` are `YYYYMMDD` CE strings while the UI shows BE; confirm no row was ever stored as BE (a `+543` display over BE data would show 3100-ish years).

### 5.5 Carry-forward

- **Step 6 (data model)**: `CL_BANK`, `CL_BANK_BR`, `CL_ACCOUNT`, `CL_COUNTER_PAYMENT_CHANNEL`, `PM_MAPPING_BANK`, `PM_PURPOSE_ACC_OPEN`, `CL_BUSINESS_PLACE`. Entity PKs confirmed here: `ClBankBrPK(bankBrCode, bankCode)` (`CLCtrlBean.java:965, 992, 1001`), `ClCounterPaymentChannelPK(bpCode, counterChannel)` (`CLCtrlBean.java:1898, 1937`), `ClBank` created by `(bankCode, branchCode)` (`CLCtrlBean.java:935`). Add a **fifth write path** to the four from step 3: *JDBC from the web tier wrapped in a real `UserTransaction` with rollback* (`CLQueryUtils.saveMappingBankBean:4174`).
- **Step 7 (cross-module)**: re-run the `CLQueryUtils.` sweep across all modules (§0.1 falsifies the earlier "verified"); record CL1I051 → PM_MAPPING_BANK → PM bill/payin as an outbound edge, and CL2I010 → CL_COUNTER_PAYMENT_CHANNEL → 10 PM screens as the module's hardest outbound dependency, with `PM2I010Action.java:1137-1138`'s message as evidence.
- **Step 8 (state model)**: `PM_MAPPING_BANK.STATUS` (0/1/2) is a genuine status column but it lives in a PM table — decide whether it belongs to CL's state model. `CL_BANK.DELETE_FLAG` is SAP-owned, not an NHA state.
- **Step 11 (user doc verify pack)**: dump `PM_PURPOSE_ACC_OPEN` (purpose codes incl. 88/99), count `CL_BANK` rows (and rows with `DELETE_FLAG` not null), count `CL_BANK_BR` rows (OQ-C4), count `CL_COUNTER_PAYMENT_CHANNEL` per `BP_CODE`, and count `PM_MAPPING_BANK` per `STATUS` × `DR_CR`.
