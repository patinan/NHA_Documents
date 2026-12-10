# CL Module — Step 5: Screen Group D (งานกระทบข้อมูลจริง, รายงาน, test screens)

Screens: CL3I010 แจ้งเตือนผู้ใช้ (+_1, _2) · CL4I010 สร้างรหัสลูกค้าในสัญญา · CL5I030 แก้ไขสถานะบ้าน (เช่าเหมา) · CL5I040 ปรับลดหน่วย (ยกเลิก Stock) · reports CL1R010 / CL1R021 / CL1R022 / CL1R051 · testLOV · test_ออก_Microsoft_Word · testBapi.
REF = `/mnt/d/workspace/SourceCode/DmEX/workspace`. Actions `nhaWEB/src/nha/cl/action/`, JSP `nhaWEB/WebContent/nha/cl/`, EJB `nhaEJB/ejbModule/nha/cl/session/`.
Conventions from step 2 §0, corrections from step 3 §0 and step 4 §0 still apply; only what is new or different is recorded here.

Menu titles verbatim from the deployed `nhaWEB/WebContent/WEB-INF/xml/cl_menu.xml`:

| ref_id | menu `<value>` | menu line | link | state |
|---|---|---|---|---|
| CL1R051 | รายงานบัญชีธนาคาร การเคหะ | `cl_menu.xml:55-59` | `nha/cl/prepareCL1R051.do` | live |
| CL3I010 | แจ้งเตือนผู้ใช้ | `cl_menu.xml:80-84` | `nha/cl/prepareCL3I010.do` | live |
| CL4I010 | สร้างรหัสลูกค้าในสัญญา | `cl_menu.xml:85-89` | `nha/cl/prepareCL4I010.do` | live |
| testLOV | ทดสอบ LOV ตัวใหม่ | `cl_menu.xml:90-94` | `nha/cl/prepareTestLOV.do` | live |
| Bapi | ทดสอบข้อมูล | `cl_menu.xml:95-99` | `nha/testBapi/Bapi.do` | live |
| test_ออก_Microsoft_Word | ทดสอบ LOV ตัวใหม่ *(copy-paste of testLOV's label)* | `cl_menu.xml:100-104` | `nha/cl/testWord.do` | live |
| CL5I030 | แก้ไขสถานะบ้าน(เช่าเหมา) | `cl_menu.xml:115-119` | `nha/cl/prepareCL5I030.do` | live |
| CL5I040 | ปรับลดหน่วย (ยกเลิก Stock) | `cl_menu.xml:120-124` | `nha/cl/prepareCL5I040.do` | live |
| CL1R010 | รายงานการตรวจนับสินค้าประจำปี | `cl_menu.xml:125-129` | `nha/cl/prepareCL1R010.do` | live |
| CL1R021 | รายงานข้อมูลโครงการรับผิดชอบ ภายในหน่วยงานฝ่าย บข. | `cl_menu.xml:135-139` | `nha/cl/prepareCL1R021.do` | live |
| CL1R022 | รายงานข้อมูลโครงการยกเลิก/ปรับลดหน่วย | `cl_menu.xml:145-149` | `nha/cl/prepareCL1R022.do` | live |

Title disagreement to record for step 10 (Appendix A): the existing per-screen SA doc for **CL5I030** is titled **แก้ไขลักษณะบ้าน**, the deployed menu says **แก้ไขสถานะบ้าน(เช่าเหมา)** (`01_screen_inventory.md:100`). Menu wins.

---

## 0. Scope and shared facts for group D

### 0.1 Bounded depth on testBapi — stated explicitly

`struts-config-bapi.xml` declares ~142 action paths and `nhaWEB/WebContent/nha/testBapi/` holds 30+ JSP pairs. This step gives the **full per-screen contract only to the `Bapi` launcher** (the single menu entry) and a **classification catalogue** of the sub-pages: JSP | BAPI | read vs WRITE-to-SAP. Individual sub-page field-by-field tracing is out of scope for the module doc; step 10 must not present the catalogue as an exhaustive per-page spec. See §8.

### 0.2 Group D is where CL stops being master data

Groups A–C are reference tables. Group D is the module's **operational corner** and it is the only place CL touches live transaction data:

- **CL4I010** writes `CT_CONTRACT.CUST_CODE` (module CT) and creates/updates the customer master in **SAP**.
- **CL5I030 / CL5I040** rewrite `CL_STOCK_ITEM` rows that RE booking and CT contract creation depend on.
- **CL3I010** writes a system-wide broadcast that every logged-in user sees.
- The four `CL1R*` reports are read-only.
- **`test_ออก_Microsoft_Word` posts a committed SAP goods movement and runs the บันทึกขาย process** (§7), and **testBapi exposes 15 SAP-posting BAPIs** (§8). Neither is a sandbox.

### 0.3 A sixth write path — free-text SQL appended by the end user

Step 3 established four write paths, step 4 added a fifth (`UserTransaction` + rollback). CL4I010 adds a category that is not a *write* path but is worse: the screen has a form field `textSql` whose contents are **string-appended into the WHERE clause** of a `SELECT * FROM CT_CONTRACT` and the resulting rows are then fed to a SAP posting loop (§1.2). Its neighbours `CL5I030`/`CL5I040` use ordinary bound queries.

---

## 1. CL4I010 — สร้างรหัสลูกค้าในสัญญา

Files: `CL4I010Action.java` (226), `PrepareCL4I010Action.java` (83); `CL4I010.jsp`, `CL4I010frm.jsp`. Mappings `struts-config-cl.xml:1845-1855`. Form bean `:4-53`.
This is a **data-repair / mass-repost tool**, not a business screen: it takes a set of contracts that have no `CUST_CODE` and pushes each one into SAP to obtain (or refresh) the customer number.

### 1.1 Screen shape

`CL4I010frm.jsp:63` — page title verbatim **สร้างรหัสลูกค้าในสัญญา**; section header `ข้อมูลสัญญา` (`:74`).
Fields:
| label (verbatim) | property | size/maxlength | note |
|---|---|---|---|
| `เงื่อนไขที่ใช้ Query :` | *(static text)* | — | shows the literal `select * from CT_CONTRACT where CREATE_BY = ?` (`CL4I010frm.jsp:80`) |
| `CREATE BY* :` | `createBy` | 20 / 20 | mandatory |
| `เงื่อนไขเพิ่มเติม(sql) :` | `textSql` | 100 / 100 | hint `(กรุณาใส่ and ด้วย)` (`:90`) |

Buttons (`CL4I010frm.jsp:120-126`): **ตรวจสอบรายการ** → `checkNullValue('query')`, **ยกเลิก** → `submitForm('add')`, **ประมวลผล** → `checkNullValue('save')`, **ออก** → `window.close()`.
Client validation is a single check (`:29-43`): if `createBy` is blank → `alert("กรุณาใส่รหัสผู้สร้างข้อมูล")` and nothing is submitted. `textSql` is **never validated**. Both submitting buttons first open `popupwait.html` as a modeless dialog (IE-only API `showModelessDialog`).

Two grids (form bean `struts-config-cl.xml:11-52`), both `disableClickRow=true`, no add/edit/remove buttons, no check column:
- `CL4I010_TableQry`, caption **ข้อมูลที่ได้**, pageSize 15, columns `contractId` | ชื่อลูกค้า (`custFirstName1`) | นามสกุล (`custLastName1`) | `MaterialNumber` (`materialNumber`).
- `CL4I010_Table`, caption **เกิดข้อมูลผิดพลาด**, pageSize 5, columns `contractId` | `Message Error` (`dueMessage`). Hidden until an error occurs.

Dead code in the JSP: `checkCallLovProjCode()` / `checkCallLovModel4()` (`CL4I010frm.jsp:138-158`) reference `projName`, `projId`, `modelId`, `modelCode`, `modelName`, `houseNoStd` — **none of those properties exists in `CL4I010Form`**, and no control calls the functions. Its server-side twin `PrepareCL4I010Action.mapLovCT3I130` (`:37-82`) is commented out at the call site (`:25`); it would have built LOVs filtered by `PROJ_ID in (select distinct PROJ_ID from CT_CONTRACT_OFF_LINE06)`. Both are leftovers of an earlier project/model-scoped version of the screen.
After an error round-trip the screen forwards to `CL4I010.jsp?mode=error` and the JSP disables the ประมวลผล button (`CL4I010frm.jsp:162-164`), so the operator must re-query before another run.

### 1.2 ตรวจสอบรายการ (`fwQuery`, `CL4I010Action.java:45-68`)

```java
List listQuery = CTQueryUtils1.queryContractWater(createBy, textSql);   // :54
if(listQuery.size() < 1){ alertMessage(request, "ไม่พบข้อมูล กรุณาตรวจสอบข้อมูลอีกครั้ง"); }
else { table.setRows(listQuery); table.setVisible(true);
       alertMessage(request, "มีข้อมูลสัญญาทั้งหมด :" + listQuery.size() + " สัญญา"); }
```
`CTQueryUtils1.queryContractWater` (`nhaWEB/src/nha/ct/action/query/utils/CTQueryUtils1.java:83-251`):
```java
sql.append(" select * ");
sql.append(" from CT_CONTRACT ");
sql.append(" where 1=1 ");
if(user != null && user.trim().length() > 0){ sql.append(" AND CREATE_BY = ? "); }   // :96-98  bound
if(textSql != null && textSql.trim().length() > 0){ sql.append(textSql); }           // :99-101 CONCATENATED
sql.append(" order by proj_id,model_id,contract_id");
```
- **`textSql` is concatenated verbatim into the SQL** (`:100`). The field accepts any 100-character fragment from the browser; there is no whitelist, no keyword filter and no server-side length check. It selects the *set of contracts that will be posted to SAP*, so a wrong (or malicious) fragment does not just return wrong rows — it decides what gets written to SAP and to `CT_CONTRACT`. HEADLINE RISK, on a par with CL1I050's `DELETE FROM CL_BANK`.
- The query is unbounded — `where 1=1 AND CREATE_BY = ?` over the whole contract master with `select *`; no paging, no row cap.
- The bean built is `CT3I050CtContractBean` and ~90 CT_CONTRACT columns are mapped (`:119-241`), including the four status columns `CT_STATUS_CODE`, `DM_STATUS_CODE`, `SR_STATUS_CODE`, `CUST_STATUS_CODE` (`:203-206`).
- The error text thrown names the wrong method: `throw new Exception("Error in method queryContractOffLine " + ...)` (`:247`) inside `queryContractWater`. It is shown to the user through `alertMessage(request, ex.toString())` (`CL4I010Action.java:63`).
- The javadoc records the author and intent: `Query CT_CONTRACT FOR UPDATE CUST_CODE FROM P'GOD` / `@author TONG` (`CTQueryUtils1.java:76-77`).

### 1.3 ประมวลผล (`fwSave`, `CL4I010Action.java:75-213`) — full trace

The button re-uses the **grid contents**, not a fresh query: `List listQuery = tableqry.getAllRows();` with the original call commented out on the same line (`:84`). Consequence: the row set comes from session state, so it is whatever the last ตรวจสอบรายการ produced.

Per contract (`:91-175`), four scalar look-ups run **inside the loop**, each by string concatenation, each with `CtrlUtils.selectString`:
| # | SQL (verbatim) | file:line | on failure |
|---|---|---|---|
| 1 | `select proj_code str from cl_project where proj_id ='<projId>'` | `:94` | rethrown → aborts the whole run |
| 2 | `select model_code str from cl_model where proj_id=<projId> and model_id='<modelId>'` | `:104` | rethrown → aborts the whole run |
| 3 | `select CONTRACT_NO STR from CT_CONTRACT where CONTRACT_ID = <contractId>` | `:114` | rethrown; if null → `throw new Exception("ไม่พบ ContractNo ของสัญญา =" + contractId)` (`:123`) |
| 4 | `select LOC_NAME STR from CL_LOCATION WHERE PROV_CODE ='<cProvince>' and AMP_CODE ='00'` | `:131` | logged only, province name left null |
| 5 | `select title_abbr str from cl_title where title_code='<titleId1>'` | `:142` | logged only, `titleName1` set to null |

Note query 2 injects `proj_id=<value>` **unquoted** — a non-numeric `PROJ_ID` would be an ORA error. Queries 1/2 exist because `queryContractWater` deliberately skips `PROJ_CODE`/`MODEL_CODE` (commented out at `CTQueryUtils1.java:172, 174`).

Then the SAP call, one per contract:
```java
try{  CTcallBapiZar.callBapiZarI001(bean); }                       // :155
catch(Exception ex1){
    CtDueLogBean duelog = new CtDueLogBean();
    duelog.setContractId(bean.getContractId().toString());
    listDueLog.add(duelog);                                        // :163
    errorMes.append("\n" + bean.getMaterialNumber());
    errorMes.append("|" + bean.getContractId());
    errorMes.append("|" + ex1.getMessage());
    errorMessages.add(errorMes.toString());                        // :169
}
```
so a SAP failure on one contract does **not** stop the loop — it is collected and the next contract is attempted. Contrast with the five look-up queries above, where an SQL failure aborts everything mid-run (the contracts already posted to SAP stay posted).

### 1.4 What `callBapiZarI001` actually does (`CTcallBapiZar.java:72-335`)

Pre-flight guards, each a hard `Exception` with verbatim Thai text (`:75-83`):
| condition | message |
|---|---|
| `custType` empty | `ไม่พบข้อมูลประเภทลูกค้า CustType` |
| `contractTypeCode` empty | `ไม่พบข้อมูลประเภทลูกหนี้ ContractTypeCode` |
| `payType` empty | `ไม่พบข้อมูลประเภทการชำระเงิน PayType` |
| `cPostcode` empty | `ไม่พบรหัสไปรษณีย์ cPostCode` |

Then the method **branches on whether the contract already has a `CUST_CODE`** (`:87`):

**Branch A — `CUST_CODE` already present → UPDATE in SAP, nothing written to Oracle.**
- `BAPI_ZAR_I_002` via `CallBapiZar.getDataBapiZarI002(b001)` (`:172`) — updates the debtor master.
- Then `BAPI_ZAR_I_003` via `CallBapiZar.getDataBapiZarI003(custCode, input)` (`:211`) — pushes classification values: `STATUSA` = `CT_STATUS_CODE` (or `A01` if null / `A06`), `STATUSD` = `CUST_STATUS_CODE` (or `D01`), and `STATUSC` = `DM_STATUS_CODE` only when non-null (`:187-209`).
- On a ZAR_I_002 failure the method writes a row to **`CT_DUE_LOG`** through `INCtrlLocal.saveIN2P010ctDueLogBean` with `DUE_TYPE='E'`, `SAVE_FLAG='I'`, `DUE_DATE` = today, then rethrows (`:173-184`).

**Branch B — no `CUST_CODE` → CREATE in SAP, then UPDATE `CT_CONTRACT`.**
```java
BapiZarI001BapiBean bapiZarI001BapiBean = CallBapiZar.getDataBapiZarI001(b001);   // :293
String oCustomer = bapiZarI001BapiBean.getBapiExportBean().getOCustomer();
bean.setCustCode(oCustomer);
CTCtrlLocal ctLocal = CtrlUtils.getCT();
ctLocal.updateCtContractByCustCode(bean.getContractId(), bean.getCustCode());     // :297
```
This is the screen's only Oracle write, and it lands in **module CT's** table:
```java
// nhaEJB/ejbModule/nha/ct/session/CTCtrlBean.java:16784-16802
String sql = "update ct_contract set cust_code ='" + custCode + "' where contract_id=" + contractId;
conn = getXAConnection(); stmt = conn.createStatement(); int row = stmt.executeUpdate(sql);
```
Write path = **(b) EJB session method doing plain JDBC** in the step-3 taxonomy, but in *CT's* session bean, not CL's; string-concatenated, no `USER_ID`/`LAST_DATE` stamp, no audit row.

Field mapping into `BAPI_ZAR_I_001` (`CallBapiZar.java:78-112`, comments verbatim): `PROJ_CODE` โครงการ · `DEBT_TYPE` ประเภทลูกหนี้ · `HOUSE_MODEL` แบบบ้าน · `TITLE_MEDI` คำนำหน้าชื่อ · `NAME1`/`NAME2` ชื่อลูกค้าคนที่ 1/2 · `STERM1` เลขที่บัตรประชาชน (left-padded to 13 with `0`, `CTcallBapiZar.java:85`) · `STERM2` โครงการ · `STREET1`/`STREET2` (address split at 60 chars) · `POSTAL` · `CITY` (`" จ. " + LOC_NAME`) · `DISTRICT` (BKK → `แขวง…เขต…`, else `ต.…อ.…`, truncated to 40) · `TEL` · `EMAIL` (hyphens stripped) · `TAX_CODE1` (`TAX_ID`, or the padded personal id when blank) · `HOUSE_NUM1` = `taxBranch` · `BNK_CODE` = `BANK_CODE + BANK_BRANCH` · `BNK_ACCOUNT` · `PRV_ACCOUNT` = `HOUSE_NO_STD` · `PIN_NMBR` = `EMPLOYEE_ID` only when `CUST_TYPE='3'` · `PYMNT_TRMS` hardcoded `"ZR01"` · `PYMNT_MTHD` (`F` prefix when payType is `K`/`S`/`L`) · `CHAR_VALUE1` / `CHAR_VALUE4` = the two status codes · `MATERIAL_NO` · `BNK_ACC_HOLDER` = `ACCOUNT_NAME` · `GROUP_KEY = "2001"` when `CTHPQueryUtils.qryContractHpAe(contractId) > 0` (เช่าซื้อเอื้ออาทร, `CTcallBapiZar.java:166-169, 285-288`).

Contract-type-driven shaping (both branches): for `CONTRACT_TYPE_CODE` `30`/`40` (ที่ดินแปลงใหญ่ / ที่ดินแปลงย่อย) `HOUSE_MODEL` is sent as null and `MATERIAL_NO` becomes `PROJ_CODE + HOUSE_NO_STD` instead of the stored `MATERIAL_NUMBER` (`:218-222, 277-281`). `getDebtType` (`:56-70`) folds contract types onto SAP debtor types: `21/22/27/75 → 20`, `51/53/56 → 50`, `61 → 60`, `71/74 → 70`, `91 → 10`.

SAP error handling (`CallBapiZar.java:167-205`): `AbapException` / `JCO.Exception` → `CallSapException`; any RETURN row with `TYPE` `E` or `A` → `CallSapException`, message decorated with `***กรุณาตรวจสอบ MATERIAL_NO=[…] และประเภทลูกหนี้ = … ใน SAP`. The outer catch in `callBapiZarI001` (`:322-334`) always writes a `CT_DUE_LOG` row prefixed `Error in method callSAPbyCustomer ` before rethrowing.

Commented-out here and relevant: the RE update after a successful SAP call —
```java
/** ตาม Update ข้อมุลลูกค้าในตาราง RE_CUST_BOOK / mod by wOr / 10/10/2006 / ไม่ Update แล้ว จึงเอาออก */
// RECtrlLocal reLocal = CtrlUtils.getRE();
// reLocal.updateAddressReCustBook(bean);     // CTcallBapiZar.java:312-320
```
so since 10/10/2006 the customer address in `RE_CUST_BOOK` is deliberately **not** synchronised when the contract's customer is (re)created. Also commented out: the branch-B `try/catch` that would have logged create failures to `CT_DUE_LOG` (`:292, 298-309`) — in branch B a `CallSapException` therefore reaches only the outer catch, and `updateCtContractByCustCode` is skipped, leaving the contract without `CUST_CODE` while SAP may already hold a customer.

### 1.5 After the loop (`CL4I010Action.java:176-207`)

- If any contract failed, the error grid is filled from `CT_DUE_LOG` — `CTQueryUtils.queryLogError(contractId)` = `select CONTRACT_ID, DUE_MESSAGE from ct_due_log where CONTRACT_ID = ? order by CONTRACT_ID, SEQ_NO` (`CTQueryUtils.java:221-261`). **No date filter**, so every historical error ever logged for that contract is shown, not just this run's.
- The messages are also appended to a **hardcoded server path**: `FileMessagesUtils.writeLines("D:/ct_offline_messages/", "create_cust_error.txt", errorMessages, true, false, false)` (`:195`), with a trailing summary line `---------- จำนวนข้อผิดพลาดทั้งหมดที่เกิดขึ้น [ N ] รายการ ----------` (`:193`). The configurable version is commented out at the top of the class (`:18-19`, `resources.file` key `file_offline`). A Windows path on a WAS/Linux host silently ends up in the `catch(Throwable)` at `:196`.
- Forward `error` → the screen with the error grid and ประมวลผล disabled.
- If nothing failed: `reset(form)` then `handleException(mapping, form, request, response, "00001", "", null)` (`:205`) → message code **00001** resolved from the `CL_MESSAGE` table (step 11 dump), and forward `add`.
- Note the success path clears both grids, so the operator has no record of what was posted other than the log file.
- `execute` swallows everything: `catch(Exception ex){ log.error(...) }` with no user-facing message (`:35-37`), and `fwSave`'s own outer catch does the same (`:209-211`) before forwarding to `success` — a mid-run abort looks to the user like the screen simply reloaded.

### 1.6 Tables

| table | operation | where |
|---|---|---|
| `CT_CONTRACT` | SELECT `*` (WHERE partly user-supplied) | `CTQueryUtils1.java:92-101` |
| `CT_CONTRACT` | **UPDATE `CUST_CODE`** | `CTCtrlBean.java:16790` |
| `CT_CONTRACT` | SELECT `CONTRACT_NO` | `CL4I010Action.java:114` |
| `CL_PROJECT` | SELECT `PROJ_CODE` | `CL4I010Action.java:94` |
| `CL_MODEL` | SELECT `MODEL_CODE` | `CL4I010Action.java:104` |
| `CL_LOCATION` | SELECT `LOC_NAME` (AMP_CODE='00') | `CL4I010Action.java:131` |
| `CL_TITLE` | SELECT `TITLE_ABBR` | `CL4I010Action.java:142` |
| `CT_DUE_LOG` | INSERT (error log, `DUE_TYPE='E'`, `SAVE_FLAG='I'`) | `CTcallBapiZar.java:182, 331` |
| `CT_DUE_LOG` | SELECT for the error grid | `CTQueryUtils.java:229-235` |
| `CT_CONTRACT_HP` (via `qryContractHpAe`) | SELECT count | `CTcallBapiZar.java:166, 285` |
| SAP | `BAPI_ZAR_I_001` (create debtor), `BAPI_ZAR_I_002` (update debtor), `BAPI_ZAR_I_003` (update classification) | `CallBapiZar.java:72, 228, …` |
| file | `D:/ct_offline_messages/create_cust_error.txt` | `CL4I010Action.java:195` |

**Guard conditions on the outbound write** (plan's "exactly which columns in which other module's tables get written"): `CT_CONTRACT.CUST_CODE` is written **only** when (1) the row was in the grid produced by the last ตรวจสอบรายการ, (2) `CUST_CODE` was empty at bean-build time, (3) all four pre-flight fields are non-empty, (4) `PROJ_CODE`, `MODEL_CODE` and `CONTRACT_NO` resolved, and (5) `BAPI_ZAR_I_001` returned without an `E`/`A` RETURN row. No status column, no ownership check, no project gate, no user-role check — any user who can open the menu entry can repost any contract in the database.

---

## 2. CL5I030 — แก้ไขสถานะบ้าน (เช่าเหมา)

Files: `CL5I030Action.java` (276), `PrepareCL5I030Action.java` (140); `CL5I030.jsp`, `CL5I030frm.jsp`. **Mappings and form bean live in `struts-config-ct-fe5.xml`, not `struts-config-cl.xml`** — actions `:8283-8288`, form bean `:60-128`.

Three different titles are in play; record all three in step 10:
| source | text |
|---|---|
| deployed menu (`cl_menu.xml:117`) | **แก้ไขสถานะบ้าน(เช่าเหมา)** |
| on-screen heading (`CL5I030frm.jsp:35`) | **แก้ไขลักษณะบ้าน** |
| existing per-screen SA doc | แก้ไขลักษณะบ้าน |

The field labels also say **ลักษณะบ้าน**, while the grid column and the dropdown label say **สถานะบ้าน**. The underlying column is `CL_STOCK_ITEM.STOCK_STATUS`.

### 2.1 Screen shape and validations

Fields (`CL5I030frm.jsp:53-121`), all marked `*`:
| label (verbatim) | property | maxlength | control |
|---|---|---|---|
| `โครงการ* :` | `projCode` (+ readonly `projName`, hidden `projId`) | 20 | LOV `lovProj`, `onchange="callprojid()"`, force-uppercase |
| `แบบบ้าน/อาคาร* :` | `modelCode` (+ readonly `modelName`, hidden `modelId`) | 20 | LOV `lovModel` with `addWhere_PROJ_ID` |
| `บ้านเลขที่ตั้งแต่* :` | `frHouseNo` | 12 | LOV `lovFrHouseNo` |
| `ถึง* :` | `toHouseNo` | 12 | LOV `lovToHouseNo` |
| `ลักษณะบ้านเดิม* :` | `stockStatusOldSelectList` | — | `webui:select`, `onBeforeSubmit="queryMain"` — **choosing it runs the search** |
| `ลักษณะบ้านใหม่* :` | `stockStatusNewSelectList` | — | `webui:select`, below the grid |

Client validations, verbatim:
- `callmodelId` with no project → `โครงการกรุณากรอกข้อมูลโครงการก่อน` (`:247`)
- house-no LOVs → `กรุณาระบุข้อมูลโครงการ ข้อมูลแบบบ้าน` / `กรุณาระบุข้อมูลโครงการก่อน` / `กรุณาระบุข้อมูลแบบบ้านก่อน` / `กรุณาระบุข้อมูลบ้านเลขที่ก่อน` (`:256-298`)
- `postLov('lovToHouseNo')`: `toHouseNo < frHouseNo` → `ช่วงบ้านไม่ถูกต้อง กรุณาตรวจสอบ` (`:322-326`) — **string comparison**, so `A10 < A9` is true and a legitimate range is rejected
- `queryMain` (`:334-361`) repeats the four checks and adds `กรุณาระบุข้อมูลบ้านเลขที่ถึงก่อน`
- `updateStausHouse` (`:363-381`): no old status → `กรุณาระบุข้อมูลให้ครบ เพื่อทำการค้นหาข้อมูลที่ต้องการแก้ไขก่อน`; no new status → `กรุณาระบุลักษณะบ้านใหม่ก่อน`
- `checkProcess()` (`:387-395`) is a **no-op double-submit guard**: `processWork` is declared and incremented inside the function, so it is always 1 and the `>1` branch is unreachable. The same dead guard is in CL5I040 (`CL5I040frm.jsp:316-324`).

Grid `statusHouseTable` (form bean `:74-94`): columns **บ้านเลขที่** (`houseNo`) | **สถานะบ้านเดิม** (`srStatusName`); `multiCheck=true`, `checkColumn=true`, `disableClickRow=true`, pageSize 10, no add/edit/remove buttons. Buttons **ตกลง** (`updateStausHouse()`) and **ยกเลิก** (`clickCancel()`), `CL5I030frm.jsp:183-185`.

### 2.2 The status dropdown is loaded once at application start, from data

Both `webui:select`s are filled from a **servlet-context** attribute, not from a code table:
```java
// nha/servlet/listener/NhaServletContextListener.java:334-338
List stockStatusList = CLQueryUtils.queryStockStatusList();
context.setAttribute("stockStatusList", stockStatusList);
log.info("Load ค่า stockStatusList เรียบร้อยแล้ว");
```
`CLQueryUtils.queryStockStatusList:3139-3174`:
```sql
Select distinct sti.stock_status,
       DECODE(sti.stock_status,'0','ว่าง','1','จอง/เช่า','2','ตัดสต๊อค') status
from ct_contract ct
inner join cl_stock_item sti on ( ct.proj_id = sti.proj_id
   and ct.model_id = sti.model_code
   and ct.sub_model_id = sti.sub_model_code
   and ct.material_number = sti.cl_material_no )
where sti.stock_status IS Not NULL and sti.stock_status <> '3'
order by sti.stock_status
```
Consequences to raise with the users:
- The list of selectable statuses is **whatever combinations exist in the data at server startup**. If no contracted stock row currently carries `2`, the option ตัดสต๊อค simply does not appear until the next restart.
- Status `3` is excluded here by the WHERE clause, but `queryStatusHouseListCl` still decodes `3` as `ซ่อมปรับปรุง` (`:3186`) and CL5I040 decodes the same `3` as `ว่างไม่พร้อมขาย` (`:3311`) — **one code, three different Thai labels across the module**.
- The join maps `ct.model_id` to `sti.model_code` and `ct.sub_model_id` to `sti.sub_model_code` — id columns against code columns. Whether this ever returns rows in production is Open Question OQ-D1 (a dropdown that comes back empty makes the whole screen unusable, silently).
- No `DELETE_FLAG` filter, so rows cancelled by CL5I040 still contribute options.

### 2.3 ค้นหา (`fwGetMainInfo`, `CL5I030Action.java:174-204`)

```java
if(!stockStatus.equals("2")){
    final List tabList = CLQueryUtils.queryStatusHouseListCl(projId, modelId, modelCode, frHouseNo, toHouseNo, stockStatus);
    table.setRows(tabList);
    if(tabList == null || tabList.isEmpty()){ alertMessage(request, "ไม่สามารถค้นหาข้อมูลได้ "); }
} else {
    alertMessage(request, "ไม่อนุญาติให้ทำการแก้ไขสถานะผ่านโปรแกรม  กรุณาตรวจสอบกับ SAP ก่อนการแก้ไขสถานะบ้าน");
    return mapping.findForward(FORWARD_SUCCESS);
}
```
(Message text verbatim, including `ไม่อนุญาติ` for `ไม่อนุญาต`.) So **ตัดสต๊อค (2) can never be the "from" status**.

`CLQueryUtils.queryStatusHouseListCl:3176-3250` builds two entirely different queries, and **nothing else**:
- Common SELECT list (`:3185-3187`): `sti.house_no, sti.stock_status,` a `CASE` giving `0→ว่าง 1→จอง/เช่า 2→ตัดสต๊อค 3→ซ่อมปรับปรุง`, `sti.cl_material_no, sti.delete_flag, sti.mat_type`.
- `stockStatus = '0'` (`:3189-3199`): adds `ct.ct_status_code` and joins `cl_stock_item sti INNER JOIN ct_contract ct ON ct.proj_id = sti.proj_id INNER JOIN ct_lease_item li ON (ct.contract_id = li.contract_id AND sti.cl_material_no = li.material_number)`, filtered by `ct.proj_id`, `ct.model_id`, `li.house_no_std BETWEEN fr AND to`, `ct.mat_type='ZREN'` and `substr(ct.contract_no,7,2) = '04'` (สัญญาเช่าเหมา — this is where "เช่าเหมา" in the menu title comes from). Note the join on `ct.proj_id = sti.proj_id` **only**, so a project's stock rows fan out across all its lease contracts.
- `stockStatus = '1'` (`:3201-3214`): `from cl_stock_item sti` alone, filtered by `sti.proj_id`, `sti.model_code`, `sti.house_no BETWEEN fr AND to`, `sti.mat_type='ZREN'`, and `cl_material_no NOT IN (` lease items of type-04 contracts with `ct_status_code in('A01','A03 ','A05')` **union** `ct_contract.material_number` where the same statuses and `contract_type_code='50'` `)`.
- **`'A03 '` is written with a trailing space in both branches** (`:3208`, `:3211`). Against a `VARCHAR2` column that never matches `A03`, so contracts in สถานะ ติดตามหนี้ leak through the NOT IN and their houses are offered as ว่าง.
- **No FROM clause is produced for any other value.** `stockStatus='3'` is filtered out of the dropdown by `queryStockStatusList`, and `'2'` is blocked by the Action, so today the gap is unreachable — but if a `3` ever appears in the dropdown the SQL is `select … and sti.stock_status = '3' order by …` with no FROM → ORA error surfaced as `เกิดข้อผิดพลาดในการค้นหา …`.
- Both branches are **string-concatenated** (`:3194-3216`), not bound. All five values come from LOV-driven fields, but `frHouseNo`/`toHouseNo` are free-text (maxlength 12).
- `stockStatus` is dereferenced with `.equals` before the blank check at `:3215`, so a null would NPE; in practice the Select always has a value.

### 2.4 ตกลง (`fwOk`, `CL5I030Action.java:66-172`) — the transition rules

Guard order:
1. `stockOldStatus.equals(stockNewStatus)` → `ไม่สามารถแก้ไขข้อมูลได้เนื่องจาก สถานะบ้านที่คุณได้เลือกเป็น "<old name>" และจะเปลี่ยนเป็น "<new name>"` (`:161`).
2. Grid empty → `ไม่มีข้อมูลที่จะทำการแก้ไข` (`:157`); nothing ticked → `กรุณาเลือกรายการที่จะแก้ไขก่อน` (`:153`).

Then per ticked row (`:92-151`), only three transitions are implemented:

| old → new | behaviour | file:line |
|---|---|---|
| `0 → 2` or `2 → 0` | refused: `ไม่จัดทำโปรแกรม  ไปเพิ่มงานในการตรวจสอบกับ SAP ก่อนการแก้ไขสถานะบ้าน` and returns immediately | `:106-108` |
| `0 → 1` (ว่าง → จอง/เช่า) | check SAP stock, then `UPDATE CL_STOCK_ITEM SET stock_status = 1`, then `BAPI_GOODSMVT_CREATE` with **move type `344`** | `:109-128` |
| `1 → 0` (จอง/เช่า → ว่าง) | check SAP stock, then `UPDATE CL_STOCK_ITEM SET stock_status = 0`, then `BAPI_GOODSMVT_CREATE` with **move type `343`** | `:129-148` |
| anything else (e.g. involving `3`) | **falls through silently** — no update, no message, and the run still ends with `แก้ไขข้อมูลเรียบร้อยแล้ว` | `:149-171` |

Status meanings are written verbatim in the code comment (`:110-115`, repeated `:130-135`):
```
บ้านมีการปรับปรุง  = 3
บ้านมีตัด stock  =2
บ้านไม่ว่าง มีการเช่า หรือ จอง  = 1
บ้านว่าง พร้อมขาย  = 0
```

Per-row guards:
- `0 → 1`: `int cutstock = ProcessCloseContractUtils.callBapiYmmI002CkStockCl(materialNumber)` (`:116`) — `BAPI_YMM_I_002` + `BapiUtils.getStatusHouseAddCouseEtc` (`ProcessCloseContractUtils.java:256-271`) returns 1 when SAP still holds the unit in stock. Condition (`:118-119`):
  ```java
  if((!ctStatusCode.equals("A01") || !ctStatusCode.equals("A03") || !ctStatusCode.equals("A05"))
     && matType.equals("ZREN") && cutstock == 0){
  ```
  **The first clause is a tautology** — a string cannot equal `A01` and `A03` at once, so at least one `!=` is always true. The contract-status guard is therefore inert; only `matType='ZREN'` and `cutstock==0` really apply. Worse, `ctStatusCode` is `null` for every row unless the search ran with old status `0` (`CLQueryUtils.java:3236-3240`), so on any other path this line throws NPE straight into the catch at `:164` → `มีข้อผิดพลาดเกิดขึ้น : java.lang.NullPointerException`.
  Else branch → `ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากบ้านไม่ว่าง` and the whole run stops at that row.
- `1 → 0`: `if(matType.equals("ZREN") && cutstock == 1)` (`:138`); else `ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากมีสัญญาในระบบ`. Note this direction requires the SAP stock check to return **1**, the opposite of the other direction.

Because every refusal does `return mapping.findForward(FORWARD_SUCCESS)` from inside the loop, **rows already processed keep their new status and their SAP posting** while the remaining ticked rows are silently skipped — a partial run that reports no error.

### 2.5 The Oracle write and the SAP posting

```java
// CLQueryUtils.java:3253-3272 / 3275-3294
" UPDATE  CL_STOCK_ITEM  SET stock_status = 1 WHERE CL_MATERIAL_NO = ? "
" UPDATE  CL_STOCK_ITEM  SET stock_status = 0 WHERE CL_MATERIAL_NO = ? "
```
Write path = **(c) static JDBC straight from the web tier, no EJB** (step-3 taxonomy). Bound parameter, plain `getDSConnection()`, auto-commit, **no `USER_ID`, no `LAST_DATE`** — the change is untraceable in the row itself. There is no `UserTransaction` despite the import at `CL5I030Action.java:16`, so the Oracle update and the SAP goods movement **cannot be rolled back together**: if `callBapiGoodSmvt` throws, the Oracle row has already changed (`:120→124`, `:139→143`).

`callBapiGoodSmvt` (`CL5I030Action.java:207-253`) builds `BAPI_GOODSMVT_CREATE`:
`GM_CODE = CODE_04` · `MATERIAL` = `CL_MATERIAL_NO` · `PLANT` = `baCode` from `CTQueryUtils3.getBaCodeByMaterialNumber(materialNumber)` (`:98`) · `ENTRY_QNT = 1`, `ENTRY_UOM = "UNI"` · `PSTNG_DATE` = today via `NhaDateTimeUtil.getPostDate` · `MOVE_TYPE` = `344`/`343` · `STGE_LOC` from a **hardcoded plant→storage-location table** (`:216-232`):

| `baCode` | storage loc |
|---|---|
| 1000 | 1003 |
| 1001 | 1101 |
| 1002 | 1201 |
| 1003 | 1301 |
| 1004 | 1401 |
| 1005 | 1501 |
| 1006 | 1601 |
| 1007 | 1701 |

Any `baCode` outside 1000-1007 leaves `storageLoc` **null** and the BAPI is called anyway. New business units added in SAP silently break this screen — Open Question OQ-D2.

COMMENTED_OUT_LOGIC: the `CT_DUE_LOG` error row for a failed goods movement is commented out (`CL5I030Action.java:243-250`, no remark, no date) — the `INCtrlLocal inLocal` at `:209` is now unused and SAP failures leave **no** trace in the database, only in the server log.

### 2.6 Tables (CL5I030)

| table | operation | where |
|---|---|---|
| `CL_STOCK_ITEM` | **UPDATE `STOCK_STATUS` = 0/1** | `CLQueryUtils.java:3259, 3281` |
| `CL_STOCK_ITEM` | SELECT (search + dropdown) | `CLQueryUtils.java:3185-3216, 3147-3152` |
| `CT_CONTRACT`, `CT_LEASE_ITEM` | SELECT (join, `contract_no` position 7-8 = `04`) | `CLQueryUtils.java:3191-3212` |
| `CL_PROJECT` / `CL_MODEL` (via LOVs `projLov`, `model1Lov`, `houseNoLov`) | SELECT | `PrepareCL5I030Action.java:59, 75, 86, 98, 120` |
| SAP | `BAPI_YMM_I_002` (stock check), `BAPI_GOODSMVT_CREATE` (move 343/344) | `CL5I030Action.java:116, 239` |

LOV filters worth carrying to step 6: `projLov` is restricted to `proj_code in (select proj_code from cl_stock_item)` (`PrepareCL5I030Action.java:59`); the house-no LOVs join `CTC.MATERIAL_NUMBER = CLSI.CL_MATERIAL_NO` (`:86, 98`) so only houses that already have a contract are listed.

---

## 3. CL5I040 — ปรับลดหน่วย (ยกเลิก Stock)

Files: `CL5I040Action.java` (110), `PrepareCL5I040Action.java` (130); `CL5I040.jsp`, `CL5I040frm.jsp`. Mappings `struts-config-ct-fe5.xml:8289-8294`, form bean `:130-181`.
Same layout as CL5I030 minus the two status dropdowns; on-screen heading matches the menu: **ปรับลดหน่วย (ยกเลิก Stock)** (`CL5I040frm.jsp:35`).

### 3.1 Screen shape

Fields: `โครงการ*` (`projCode`/`projName`/`projId`), `แบบบ้าน/อาคาร*` (`modelCode`/`modelName`/`modelId`), `บ้านเลขที่ตั้งแต่*` (`frHouseNo`), `ถึง*` (`toHouseNo`) — same maxlengths as CL5I030, but the handlers fire `onblur` instead of `onchange` (`:57, 75, 93, 103`).
The search is not started by a button: `postLov('lovToHouseNo')` submits `queryMainInfo` as soon as the ถึง LOV closes with `toHouseNo >= frHouseNo`, else `ช่วงบ้านไม่ถูกต้อง กรุณาตรวจสอบ` (`:281-297`). Typing the range by hand therefore never searches.
Buttons: **ตกลง** → `updateDeleteFlagHouse()` (guard: `toHouseNo` empty → `กรุณาระบุข้อมูลให้ครบก่อน`), **ยกเลิก** → `clickCancel()` (`:155-157, 299-315`).
Grid `statusHouseTable` (form bean `:143-180`), `multiCheck`, pageSize 10 (overridden at runtime to the full row count, `CL5I040Action.java:89`): **MaterialNumber** (`materialNumber`) | **บ้านเลขที่ตามผัง** (`houseNo`) | **บ้านเลขที่ตามจริง** (`houseNoAtc`) | **แบบบบ้าน** (`modelName`) | **ทำเล** (`subModelName`) | **สถานะบ้าน** (`srStatusName`) | **Mattype** (`matType`).
Two label/field defects to carry into the migration: column 2's field is **`houseNoAtc`** while the bean setter is `setHouseNoAct` (`CLQueryUtils.java:3340`) — the บ้านเลขที่ตามจริง column is always blank; and column 3's label is misspelled **แบบบบ้าน**.

### 3.2 ค้นหา (`fwGetMainInfo`, `CL5I040Action.java:77-100`)

`CLQueryUtils.queryStatusHouseList:3299-3355` (note: no `Cl` suffix — a different method from CL5I030's):
```sql
select * from (
  select a.cl_material_no, a.house_no, a.house_no_act, a.proj_id, m.model_name, sm.sub_model_name,
         decode(a.stock_status,'0','ว่างพร้อมขาย',decode(a.stock_status,'1','ไม่ว่าง',
                decode(a.stock_status,'2','ตัดสต๊อค',decode(a.stock_status,'3','ว่างไม่พร้อมขาย')))) as stock_status,
         c.title_name||b.cust_first_name1||'  '||b.cust_last_name1 name,
         tp.contract_type1, a.mat_type
  from cl_stock_item a
  left outer join ct_contract b on a.cl_material_no = b.material_number
       and (b.ct_status_code in ('A01','A03','A05') or (b.ct_status_code='A04' and cust_status_code='D11'))
       and b.contract_type_code in ('10','20','30','40','50','60','70')
       and substr(b.contract_no,7,2) between '01' and '06'
  left outer join cl_title c on b.TITLE_ID1 = c.TITLE_CODE
  left outer join ct_status w on b.ct_status_code = w.ct_status_code
  left outer join cust_status e on b.cust_status_code = e.CUST_STATUS_CODE
  left outer join cl_model m on a.proj_id = m.proj_id and a.model_code = m.model_code
  left outer join ct_contract_type1 tp on substr(b.contract_no,7,2) = tp.contract_type_code1
  left outer join cl_sub_model sm on a.proj_id = sm.proj_id and a.sub_model_code = sm.sub_model_code
  where (a.delete_flag <> 'Y' or nvl(a.delete_flag,'N') = 'N')
    and a.proj_id = '<projId>' and a.model_code = '<modelCode>'
    and a.house_no between '<frHouseNo>' and '<toHouseNo>' )
where CONTRACT_TYPE1 is null
```
- The outer `where CONTRACT_TYPE1 is null` is the real business rule: **only stock rows with no matching live contract may be cancelled**. `CONTRACT_TYPE1` is non-null exactly when the outer join to `CT_CONTRACT` found a live contract of type 01-06 whose status is `A01`/`A03`/`A05`, or `A04` with `CUST_STATUS_CODE='D11'`.
- Empty result → `ไม่พบข้อมูลที่ต้องการค้นหา เนื่องจากยังมีสัญญาที่ Active อยู่ หรือบ้านนี้เป็นปิดสัญญาโอนกรรมสิทธิ์ไปแล้ว` (`CL5I040Action.java:91`) — the message states the rule in the users' words.
- `ct_status` (`w`) and `cust_status` (`e`) are joined but **never selected** — dead joins.
- Here `A03` is written **without** the trailing space that breaks CL5I030 (§2.3).
- Concatenated, not bound (`:3322-3324`).
- `(a.delete_flag <> 'Y' or nvl(a.delete_flag,'N') = 'N')` — already-cancelled rows are excluded, so the screen is idempotent.
- Same duplicate-natural-key hazard as everywhere in `CL_STOCK_ITEM`: rows are keyed on `CL_MATERIAL_NO` for the write but selected by `PROJ_ID + MODEL_CODE + HOUSE_NO`.

### 3.3 ตกลง (`fwOk`, `CL5I040Action.java:56-75`)

No status guard, no SAP call, no confirmation — nothing but:
```java
List list = table.getCheckedObjects();
if(list.size() > 0){ CLQueryUtils.updateFlagDeleteClStockItem(list); }
else { alertMessage(request, "ยังไม่ได้เลือกรายการ"); }
… alertMessage(request, "แก้ไขข้อมูลเรียบร้อยแล้ว"); resetForm(request, form);
```
`CLQueryUtils.updateFlagDeleteClStockItem:3358-3383`, comment verbatim `//update ทำการปรับปรุง Flag การลบข้อมูล ถ้าเป็นรายการที่ถูกลบจาก MM แล้ว จะมีค่า = 'Y'`:
```java
for(Iterator iter = tableCheckedObjectsList.iterator(); iter.hasNext(); ){
    materialNumber = ((CtContractBean)iter.next()).getMaterialNumber();
    statementSql = " UPDATE CL_STOCK_ITEM SET delete_flag = 'Y', last_date = sysDate " +
                   " where cl_material_no = '" + materialNumber + "' ";
    conn = getDSConnection();                 // :3372  opened INSIDE the loop
    ptm = conn.prepareStatement(statementSql);
    int update = ptm.executeUpdate();
}
…
} finally{ closeResources(rs, ptm, null); }    // :3381  conn passed as null
```
Findings:
- **Connection leak.** A fresh connection is taken per ticked row and the `finally` closes only the last statement, passing `null` for the connection. Ticking 200 houses leaks 200 pooled connections. This is the most likely production failure of the screen.
- Write path = **(c) static JDBC from the web tier**, string-concatenated even though the value is a material number, auto-commit per row → a mid-loop failure leaves the earlier rows cancelled.
- `LAST_DATE` is stamped, **`USER_ID` is not** — the row does not record who cancelled the unit.
- `DELETE_FLAG='Y'` is a soft delete; the row stays and keeps its `STOCK_STATUS`, which is exactly what creates the duplicate-natural-key twins recorded in the module memory.
- The success alert fires even when zero rows were actually updated (no `update` count check).

### 3.4 Tables (CL5I040)

| table | operation | where |
|---|---|---|
| `CL_STOCK_ITEM` | **UPDATE `DELETE_FLAG='Y'`, `LAST_DATE=sysdate`** | `CLQueryUtils.java:3369-3370` |
| `CL_STOCK_ITEM` | SELECT | `CLQueryUtils.java:3314-3324` |
| `CT_CONTRACT`, `CL_TITLE`, `CT_STATUS`, `CUST_STATUS`, `CL_MODEL`, `CT_CONTRACT_TYPE1`, `CL_SUB_MODEL` | SELECT (outer joins) | `CLQueryUtils.java:3315-3320` |
| LOVs `projLov`, `model1Lov`, `houseNoClLov`, `lovHouseNo` | SELECT | `PrepareCL5I040Action.java:49, 65, 76, 88, 110` |

### 3.5 Who else writes these two columns — CL does NOT own them

Sweep of `update … CL_STOCK_ITEM set STOCK_STATUS` across the whole source tree (evidence for step 7, pointers only):

| module | file:line |
|---|---|
| CL | `CLQueryUtils.java:2257, 2281, 2308` (other CL screens), `:3259, 3281` (CL5I030) |
| CT | `CT3I090_6Action.java:344, 346`; `CTQueryUtils.java:4827`; `CTQueryUtils1.java:25843` |
| OD | `ODQueryUtils.java:1652` |
| PC | `PC4I010_1Action.java:252`; `PCQueryUtils.java:3326` |
| Batch | `CancelDMConstants.java:20`; `ProcessCloseSequester.java:338`; `AbstractProcessHpSaleUtils.java:2796`; `ProcessCancelDueTaBank.java:423`; `ProcessTaBankFor01Utils.java:1107`; `ProcessCloseContractUtils.java:617` |

`CL_STOCK_ITEM` itself is referenced by 9 CL files, 21 CT, 7 PC, 10 batch, 2 RE, 2 OD, 2 IN and 1 DM. **CL5I030/CL5I040 are two writers among a dozen**, and the only ones that a user drives by hand; the batch writers can overwrite a manual correction at any time. Step 8 must decide the state model with that in mind, and step 11's verify pack needs the row-count-per-status figures (with the `MAX()` scalar-subquery guard against `DELETE_FLAG='Y'` twins).

---

## 4. CL3I010 — แจ้งเตือนผู้ใช้ (+_1, _2)

Files: `CL3I010Action.java` (232), `CL3I010_1Action.java` (349), `CL3I010_2Action.java` (86), `PrepareCL3I010Action.java` (88), `PrepareCL3I010_1Action.java` (152), `PrepareCL3I010_2Action.java` (~90); `CL3I010.jsp` + `CL3I010Frm.jsp`, `CL3I010_1.jsp` + `CL3I010_1Frm.jsp`, `CL3I010_2.jsp` + `CL3I010_2Frm.jsp`. Mappings `struts-config-cl.xml:1606-1627`, form beans `:54-127`, section comment `<!-- Admin แจ้งเตือนผู้ใช้ -->` / `<!-- จบระบบแจ้งเตือนผู้ใช้ -->`, author tag `by wOr` (`:1629`).
All six classes are the untouched framework skeleton (`Action Standard เพื่อเป็น โครงร่างในการทำไฟล์ Action อื่นๆ` + `@todo แก้ package ให้เป็นของท่านเอง` headers, and `//package nha.ct.action;` left commented above the real package line).

This is the module's **broadcast** screen: an administrator writes an HTML message with a start/stop timestamp, and every user of the whole system gets it in a popup. It is the only CL screen whose output reaches every module's users directly.

### 4.1 CL3I010 — the maintenance list

Search: a single field **ข้อความ** (`message`, maxlength 255, size 20 — `CL3I010Frm.jsp:44-47`); buttons **ค้นหา** → `submitForm('query')` and **ยกเลิก** → `clearAllValues()` + `submitForm('cancel')` (`:56-58, 20-25`).
Grid `alertMessageTable` (form bean `:62-92`): **วัน/เวลาเริ่มต้น** (`startDate`, format `d MMM yyyy <br> HH:mm 'น.'`) | **วัน/เวลาสิ้นสุด** (`stopDate`, same format) | **ข้อความ** (`message`) | hidden `seq` | **ผู้แจ้งเตือน** (`author`). `displayAddButton=true`, `displayRemoveButton=true`, `disableClickRow=false` — the only CL group-D grid that is fully interactive.
`beforeSubmit` (`CL3I010Frm.jsp:103-128`) routes the grid events:
- `addRow` → `openDGDialog("nha/cl/prepareCL3I010_1.do?programID=CL3I010_1&mode=add",1200,600,"")`
- `clickRow` → same popup with `mode=update&seq=<hidden seq of the clicked row>`
- `removeRow` → `กรุณาเลือกรายการที่ต้องการลบ` when nothing is ticked, else `confirm('คุณแน่ใจที่จะลบหรือไม่')`

`fwQuery` (`CL3I010Action.java:119-138`) calls `CLQueryUtils.queryAlertMessage(message, null)` — **`currentDate` is passed as null**, so the maintenance list shows every row ever created, expired or not, ordered by `LAST_DATE`. Empty result sets the form field `noDataMessage` to `ไม่พบข้อมูล`, but the `<label>` that displayed it is commented out in the JSP (`:74-80`) — so an empty search shows an empty grid with no message. The `alertMessage(request,"ไม่สามารถค้นหา Alert Message ได้")` that used to fire is commented out too (`CL3I010Action.java:133`).
Query (`CLQueryUtils.queryAlertMessage:258-318`): `SELECT SEQ, MESSAGE, AUTHOR, START_DATE, STOP_DATE, USER_ID, LAST_DATE From CL_ALERT_MESSAGE` + optional `Where MESSAGE Like ?` + optional `? Between START_DATE And STOP_DATE`, `Order By Last_Date`. Fully bound. **On any exception it returns `null`, not an exception** (`:312-314`) — `fwQuery` then treats it as "no rows", so a database failure is indistinguishable from an empty result.

`fwDelete` (`:60-96`) is the module's cleanest write:
```java
transaction = getUserTransaction();
transaction.begin();
CtrlUtils.getCL().deleteAlertMessage(alertList);
transaction.commit();
… catch → transaction.rollback(); alertMessage(request, "เกิดข้อผิดพลาดขณะพยายามลบข้อมูล");
```
then `table.setCheckedAll(false)`, `ลบข้อมูลเรียบร้อยแล้ว`, and re-runs `fwQuery`. Write path = **(e) web-tier JTA `UserTransaction` with rollback** (the CL1I051 pattern from step 4) wrapped around an EJB call — the only place in CL where both appear together.
`CLCtrlBean.deleteAlertMessage:1991-2004` just loops and calls `saveAlertMessage` with `saveFlag='D'`; `saveAlertMessage:2044-2053` does `local.remove()` — a **physical DELETE** of the `CL_ALERT_MESSAGE` row. This is the third physical delete found in CL (after `CL0I030` in step 2 and `cl1I020DeleteTbClProject` noted in the plan), so the step-2 claim that CL0I030 is the only one is confirmed false a second time.
Note `saveAlertMessage` **does** call `sessionContext.setRollbackOnly()` on a lookup failure (`CLCtrlBean.java:2018`) — the exception to step 4 §0.2's finding that CL code never marks the transaction for rollback.
`executeAlertMessageTable` (`:181-196`) still contains a stray `alertMessage(request,"add")` debug call on the add event (`:187`).

### 4.2 CL3I010_1 — the add/edit popup

Opened only as a dialog (1200×600). Fields (`CL3I010_1Frm.jsp`), all mandatory (`*`):
| label | property | control |
|---|---|---|
| `ข้อความ HTML *` | `message` | **Froala WYSIWYG editor** (`#edit`) mirrored into a readonly `<textarea name="message" rows=25 cols=80>`; the editor writes beautified HTML into the textarea on every change (`:218-241`) |
| `วันที่เริ่ม *` + `เวลา` | `startDate` (`webui:date`) + `startHour`/`startMinute` (maxlength 2 each) | `:121-127` |
| `วันที่สิ้นสุด *` + `เวลา` | `stopDate` + `stopHour`/`stopMinute` | `:135-140` |
| `ผู้แจ้งเตือน *` | `author` (size 10, **no maxlength**) | `:149-150` |

Buttons **ตกลง** → `checkCommitForm('ok')` and **ยกเลิก** → `opener.submitForm('refresh'); window.close()` (`:178-179`).
Client validation (`:197-215`) is one loop over `message`, `webuistartDate`, `webuistopDate`, `author`: any blank → `กรุณาระบุข้อมูลให้ครบถ้วน`. **Hours and minutes are not validated**, and there is no start<stop check anywhere, client or server.
Dead helper `chklen(obj)` (`:191-195`) calls `obj.length()` on a DOM element — would throw if ever wired up; nothing calls it.

`fwSave` (`CL3I010_1Action.java:160-271`):
- Date + time are merged with `Calendar` (`:167-214`). **`startDate.set(Calendar.HOUR, startCalendar.get(Calendar.HOUR_OF_DAY))`** (`:192`, and `:206` for stop) mixes the 12-hour field with a 24-hour value: setting `HOUR` (0-11) to e.g. `15` rolls the calendar forward. Combined with the `AM_PM` field left at whatever "now" is, an afternoon start time can land on the wrong half-day or the next day. Worth a live check against existing rows — Open Question OQ-D3.
- A time that will not parse is only logged (`cannot parse Time`, `:199, 213`) and the date silently keeps the current clock time.
- Length guard: `if(message.length() > 4000)` → `ข้อความยาวเกินไป \n- ข้อกำหนด : ไม่เกิน 4000 ตัวอักษร\n - ที่อยู่ในช่องพิมพ์ : [<n>]` (`:218-221`). The limit counts the **generated HTML**, not the visible text, so a short message with heavy formatting can be refused.
- `saveFlag` is derived from the popup's `mode`: `update → 'U'`, `add → 'I'`, anything else → blank (`:231-234`). A blank `saveFlag` reaches `CLCtrlBean.saveAlertMessage` and matches none of the three branches, so `local` stays null and `local.setAuthor(...)` at `:2055` NPEs.
- `USER_ID` = logged-in user, `LAST_DATE` = now, `AUTHOR` = the free-text field. Insert takes its `SEQ` from `getNextRunningNo(TABLE_NAME_CL_ALERT_MESSAGE, 'SEQ', …)` (`CLCtrlBean.java:2030`).
- **No `UserTransaction` here** — the popup calls `cllocal.saveAlertMessage(bean)` directly (`:256`), unlike the delete path.
- After a successful save: `request.getSession().getServletContext().setAttribute("alertMessageUpdate", now)` (`:267`) — this application-scope timestamp is what re-triggers the popup for everyone (§4.4). Then `บันทึกข้อมูลเรียบร้อยแล้ว` and forward `closepopup`.
- COMMENTED_OUT_LOGIC with a dated remark: `//user ให้ยกเลิกเมทรอด deleteOldAlertMessage แก้โดย apiwich.s 9/11/2560` above `//CTQueryUtils1.deleteOldAlertMessage();` (`:253-254`). Since **9/11/2560 (2017-11-09)** expired messages are no longer purged on save, so `CL_ALERT_MESSAGE` grows without bound and the maintenance list (which ignores dates, §4.1) shows the full history.
- `fwQuery` in this class is entirely commented out (`:134-147`), as is `fwUpdate` (`:91-108`, moved to `PrepareCL3I010_1Action.fwUpdate`) and `executeAlertMessageTable` (`:301-316`).

`PrepareCL3I010_1Action`: `mode=update` → `fwUpdate` (`:64-107`) loads by `seq` via `CLQueryUtils.queryAlertMessageBySeq` (bound, `:198-256`) and splits the timestamps back into date + hour + minute; failure → `เกิดข้อผิดพลาดขณะค้นหาข้อมูล` and `closepopup`. `mode=add` → `resetForm` seeds both dates and both times with **now** (`:115-133`), so an unedited save creates a message whose window is zero-length. `mapLov` is an empty stub in both prepare classes.

### 4.3 CL3I010_2 — the popup users actually see, and its four auto-messages

`PrepareCL3I010_2Action.execute:49-70`:
```java
String bpCode = getBpCode(request);
List alertMessageList = CLQueryUtils.queryAlertMessage2(null, NhaDateTimeUtil.getNowTimestampForLastDate(), bpCode);
table.setRows(alertMessageList);
table.setPageSize(table.getRowCount() <= 50 ? 0 : 50);
request.getSession().setAttribute("countMessage", String.valueOf(alertMessageList.size()));
```
`alertMessageList` is dereferenced at `:68` without a null check, and `queryAlertMessage2` returns `null` on any SQL error (`CLQueryUtils.java:546-548`) → **any failure in that very large query throws NPE inside the popup**.

`CLQueryUtils.queryAlertMessage2:320-552` is the important discovery of this step. It is **not** a filtered copy of `queryAlertMessage`: it is the manual message table `UNION`ed with **three live-computed system messages** (a fourth is commented out), all scoped to the caller's `BP_CODE`:

| # | source | what the message says | file:line |
|---|---|---|---|
| base | `CL_ALERT_MESSAGE` where `? Between START_DATE And STOP_DATE` | the administrator's own text, rendered as `ข้อความ : <BR>… <BR><BR>ผู้แจ้ง : <author> / <start_date><HR/>` | `:327-335, 533-537` |
| U-1 | `CT_CONTRACT` + ~15 tables, grouped per หน่วยงาน | `<bp_short_name> รอซ่อมมีสัญญา …` / `ครบกำหนดส่งมอบมีสัญญา …` / `ไม่ได้บันทึกวันที่รับมอบอาคาร(CT5I050)` + `พิมพ์รายงานรายหน่วย (CT1R181)`, counted per contract type (เช่าซื้อ / เช่าซื้อ คบส. / etc.) | `:337-407` |
| U-2 | `CT_CONTRACT` + `CT_DOC_TRANSFER` | `<bp_short_name> มีสัญญา<type> ไม่ได้บันทึกเลขที่ส่งมอบต้นฉบับสัญญา(CT3I300) จำนวน N ฉบับ พิมพ์รายงานส่งมอบต้นฉบับสัญญา สถานะ รอส่ง (CT3R300)`; hardcoded cut-off `create_date > '20200930'` and agents `36400/36500/36600/36700` | `:409-434` |
| U-3 | `V_CONTRACT_LEASE` (สัญญาเช่าจัดประโยชน์, `contract_type_code = 70`) | 📢 `<bp_short_name> สัญญาเช่าจัดประโยชน์` + coloured counts `กำลังจะถึงกำหนดครบสัญญา (4 เดือน)` / `… ภายใน 3 เดือน` / `หมดสัญญาแล้ว` + a link `<a href="nha/ct/prepareCT1R200.do?programID=CT1R200">` | `:441-502` |
| U-4 | `CL_BUSINESS_PLACE` | **commented out** — a notice to `36400/36500/36600/36700` about CT3I301 / FB60 posting rules | `:436-440` |

All four carry `AUTHOR='ระบบอัตโนมัติ'`, `USER_ID='ระบบอัตโนมัติ'`, `START_DATE=sysdate`, `STOP_DATE=sysdate+1`, `SEQ=0`. The final `Order By 7 desc` sorts by the 7th select-list column (`LAST_DATE`), putting the auto rows first.

Scoping by `bpCode` is a three-way branch repeated in U-1 and U-3 (`:391-404`, `:477-494`):
| condition on `bpCode` | filter |
|---|---|
| `substr(bpCode,3,3) = '000'` (ฝ่าย/กอง level) | `bp_code in (… pm_cost_ctr/pm_profit_ctr … where f_code = ?)` |
| `substr(bpCode,4,2) = '00'` and bpCode in `52500, 55500, 58500, 61500, 43400, 44400` | `… where BP_CODE_CENTER = ?` |
| `substr(bpCode,4,2) = '00'` otherwise | `… where ND_CODE = ?` |
| `substr(bpCode,5,1) <> '00'` *(sic — a 1-char substring compared to a 2-char literal, so this is always true)* | `bp_code = ?` |
| `substr(bpCode,1,2) = '78'` (U-3 only) | no `bp_code` filter at all, but `area_size >= 2000` | 
The last row's condition `!"00".equals(bpCode.substring(4, 5))` compares a **one-character** substring with `"00"` — never equal, so the branch always fires when the earlier ones do not. Also `bpCode` is dereferenced with `substring` without a null/length check: a user whose `BP_CODE` is null or shorter than 5 characters makes the popup throw. Open Question OQ-D4.
Parameter binding at `:517-523`: `bpCode` is bound twice unconditionally and a third time unless it starts with `78` — the count must match the branches taken, and there is no assertion that it does.
Dependencies for step 7: `PM_COST_CTR`, `PM_PROFIT_CTR`, `CL_BUSINESS_PLACE`, `CL_BUSINESS_AREA`, `CL_DEPT_ORDER`, `V_CL_PROJECT`, `V_CL_PROJ_TYPE`, `V_CONTRACT_LEASE`, `CT_CONTRACT`, `CT_CONTRACT_CODE`, `CT_CONTRACT_STATUS`, `CT_CONTRACT_TYPE1`, `CT_CONTRACT_LP`, `CT_TERM_OF_PAYMENT`, `CT_CHANGE_MATURE_DATE`, `CT_CHANGE_STATUS`, `CT_DOC_TRANSFER`, `CT_AUTHORIZED`, `CT_STATUS`, `CUST_STATUS`, `DM_STATUS`, `SR_STATUS`, `CL_TITLE`, `CL_MODEL`, `CL_SUB_MODEL`, `CL_STOCK_ITEM`, `CL_PROJECT`.

Popup UI (`CL3I010_2Frm.jsp`): header `.:: ข้อมูลแจ้งผู้ใช้งาน ::.` rewritten by script to `.:: ข้อมูลแจ้งผู้ใช้งาน ( <countMessage> ) ::.` (`:74, 108`); a clock include; the message list inside `<div style="height:320px; overflow-y:auto">` with `displayHeader=false`, `displayNavigator=false`, `pageSize=0` (form bean `:112-126`) — a single unlabelled column that renders the stored HTML. The **ตกลง / close button is commented out** (`:86-90`), so the dialog can only be dismissed by the window chrome. `window.attachEvent('onload', … actionForm.btnOk.focus())` at `:46-49` therefore targets a button that no longer exists, and `attachEvent` is IE-only.
`CL3I010_2Action` has one method, `fwQuery`, whose entire body is commented out (`:65-84`).

### 4.4 How the broadcast is triggered

`alertmessage.jsp` (62 lines) is `<%@include%>`d by `menu.jsp:399` and `WEB-INF/common-pages/footer.jsp:1`, i.e. on effectively every page:
```java
Timestamp show = (Timestamp)session.getAttribute("isAlertShow");
if(show == null){
    int count = CLQueryUtils.countCurrentAlertMessage();
    //  if(count > 0){                       <-- guard commented out, :8 and :28
        openDGDialog("/nha/cl/prepareCL3I010_2.do?programID=CL3I010_2",800,1000,"");
        session.setAttribute("isAlertShow", now);
} else {
    Timestamp isUpdate = (Timestamp)application.getAttribute("alertMessageUpdate");
    if(isUpdate != null && show.compareTo(isUpdate) < 0){
        int count = CLQueryUtils.countCurrentAlertMessage();
        if(count > 0){ openDGDialog("/prepareCL3I010_2.do?programID=CL3I010_2",800,1000,""); … }
    }
}
```
Findings:
- **First open per session is unconditional.** The `if(count > 0)` guard is commented out in the first branch (`alertmessage.jsp:8, 28`), so `countCurrentAlertMessage()` runs a `SELECT COUNT(*)` and its result is discarded — every user gets the popup once per login even when there is no message. (With the three auto-messages of §4.3 it is rarely empty in practice, but the count query is still wasted.)
- **The re-open URL is broken.** The re-trigger branch uses `openDGDialog("/prepareCL3I010_2.do?…")` (`:44, 49`) — missing the `/nha/cl` path segment that the first branch has (`:16, 21`). So after an administrator saves a new message, users who already saw the popup this session get a **404 dialog**, not the message. This is the single most user-visible defect in the group. Open Question OQ-D5 / migration must fix it.
- `alertMessageUpdate` lives in the **servlet context**, so it is per-JVM: in a clustered deployment only users on the node where the save happened are re-notified.
- `countCurrentAlertMessage()` = `Select Count(*) From CL_ALERT_MESSAGE Where ? Between START_DATE And STOP_DATE` (`CLQueryUtils.java:45`), bound to now; it counts only the manual rows, never the auto-messages. The overload `countCurrentAlertMessage(String programId)` (`:134-167`) appends `AND programId LIKE ?` — **`CL_ALERT_MESSAGE` has no `PROGRAMID` column** in the schema or in any other query in this file, so that overload can only ever hit the `catch` and return `-1`; nothing in CL calls it.

### 4.5 Tables (CL3I010)

| table | operation | where |
|---|---|---|
| `CL_ALERT_MESSAGE` (`SEQ`, `MESSAGE`, `AUTHOR`, `START_DATE`, `STOP_DATE`, `USER_ID`, `LAST_DATE`) | INSERT / UPDATE via entity bean | `CLCtrlBean.java:2032-2058` |
| `CL_ALERT_MESSAGE` | **physical DELETE** (`local.remove()`) | `CLCtrlBean.java:2049` |
| `CL_ALERT_MESSAGE` | SELECT (list, by seq, count) | `CLQueryUtils.java:265, 210, 45` |
| ~27 CT / CL / PM tables and views | SELECT (auto-messages) | `CLQueryUtils.java:337-502` |
| running-number table (via `getNextRunningNo`) | next `SEQ` | `CLCtrlBean.java:2030` |

Step 11 verify pack additions: `COUNT(*)` on `CL_ALERT_MESSAGE`, the count of rows whose `STOP_DATE < sysdate` (the un-purged backlog since 2017), `MIN(START_DATE)`/`MAX(STOP_DATE)`, and `MAX(LENGTH(MESSAGE))` (against the 4000 guard). Also confirm whether `CL_ALERT_MESSAGE` really has no `PROGRAMID` column.

---

## 5. Reports CL1R010 / CL1R021 / CL1R022 / CL1R051

### 5.1 How all four work — no server-side query exists in the repo

Every CL report is a **criteria form only**. There is no `*R*Action` class: the mappings are `prepare<ID>` → `Prepare<ID>Action` plus a **type-less** action for the submit path (`struts-config-cl.xml:1861-1863, 1887-1889, 1893, 1914`), because the form is never posted to Struts at all. `preSubmitForm()` ends with `changeURLReport()` (`includes/report-js.js:144-153`):
```javascript
document.forms[0].target = "_blank";
document.forms[0].action = getReportServer() + sys + "/" + document.forms[0].reportID.value + ".rpt" + getWebUiDate();
```
so the browser posts straight to the **Crystal Reports server** at `<reportServer>/CL/<reportID>.rpt`, carrying every `promptp_*` hidden field as the report's parameters. **No `.rpt` file exists anywhere in the reference project** — the SQL behind all four reports lives outside the repo, on the report server.

Consequences for the migration and for step 10:
- The report content cannot be specified from this source tree. Only the **criteria contract** (report id, parameter names, value formats) is recoverable, and that is what is recorded below.
- Dates are converted client-side from BE to CE and packed as `yyyyMMdd` strings (`CL1R010frm.jsp:45-54`, `CL1R051frm.jsp:74-98`) — the `-543` is applied in JavaScript, so the `.rpt` receives CE.
- Every form carries `init=pdf`, `sys=CL`, `programID`, `reportDisplay`, and `promptp_userName` / `promptp_user_name` (the logged-in user's name, printed on the report header).
- The 4 reports = the migration's **hard dependency on the report server**; the module memory already records that dropping a filter table (RE1R150/160 case) makes migrated reports come back empty. Same class of risk here: the `.rpt` may filter on things the new screen never sends. Open Question OQ-D6.

### 5.2 CL1R010 — รายงานการตรวจนับสินค้าประจำปี

`PrepareCL1R010Action.java` (144), `CL1R010.jsp`, `CL1R010frm.jsp` (16 KB). Form bean `struts-config-cl.xml:1419-1440`.
`execute` bypasses the mapping and returns `new ActionForward("/nha/cl/CL1R010.jsp")` directly (`:135`) — same for CL1R051 (`:86`).

| criterion (verbatim label) | property | maxlength | LOV |
|---|---|---|---|
| `ตั้งแต่วันที่ :` / ` ถึงวันที่ :` | `stDate` / `enDate` (`webui:date`) | — | date picker, `onBlur="checkDate()"` |
| ฝ่ายบริหารชุมชน | `baCode` / `baNameTh` | 4 | `CLBusinessAreaLov` |
| กองบริหารชุมชน | `deptCode` / `deptName` | 5 | `CLDepartmentPlaceLov` |
| สำนักงานเคหะชุมชน | `bpCode` / `bpName` | 5 | `CLBusinessPlacePerDeptLov` |
| โครงการ | `projCode` / `projName` / `projId` | 10 | `projLov` |
| `แสดงรายงาน :` (required) | `reportType` radio | — | `1` รายอาคาร · `2` สรุปรายอาคารแยกตามสถานะ Stock · `3` สรุปรายอาคารแยกตามภาพอาคาร |

`reportType` selects the `.rpt`: `1 → CL1R010`, `2 → CL1R010_1`, `3 → CL1R010_2` (`CL1R010frm.jsp:76-84`). Parameters sent: `promptp_baCode`, `promptp_deptCode`, `promptp_bpCode`, `promptp_projCode`, `promptp_st_date`, `promptp_end_date`, `promptp_userName` (`:105-113`).
`validateForm()` returns `true` unconditionally — the ฝ่ายการบริหารชุมชน required-check is commented out (`:29-40`), so the report can be run with no filter at all.
Cascading LOV validations, verbatim: `กรุณาระบุรหัสฝ่ายการบริหารชุมชน` (`:252`, `:280`), `กรุณาระบุรหัสกองการบริหารชุมชน` (`:297`), `กรุณาระบุรหัสฝ่ายบริหารชุมชน` (`:363`), `กรุณาระบุรหัสกองบริหารชุมชน` (`:379`), `กรุณาระบุรหัสสำนักงานเคหะชุมชน` (`:395`), `กรุณาระบุโครงการก่อน` (`:416`).
COMMENTED_OUT_LOGIC: the whole **แบบบ้าน** + **บ้านเลขที่** criteria block including its own `reportType` radios `1 เอื้ออาทร` / `2 เคหะชุมชน` (`CL1R010frm.jsp:184-220`), their `promptp_modelCode` / `promptp_houseNo` parameters (`:65-66, 111-112`), `checkHouseNoLov()` (`:316-343`), and the `model2Lov`/`houseNoLov` mappings in the prepare action (`PrepareCL1R010Action.java:95-120`). So the report can no longer be narrowed below project level, and the เอื้ออาทร/เคหะชุมชน split is gone. Also dated: `// modified by kachen; on 14-Jul-2009` replaced the two `SUBSTR(BP_CODE,…)`-filtered LOVs with the dedicated `CLDepartmentPlaceLov` / `CLBusinessPlacePerDeptLov` (`:55-57, 71-73`).

### 5.3 CL1R021 — รายงานข้อมูลโครงการรับผิดชอบ ภายในหน่วยงานฝ่าย บข.

`PrepareCL1R021Action.java` (140), `CL1R021frm.jsp` (9.8 KB). Form bean `struts-config-cl.xml:1183+`, mappings `:1858-1863`. The log line still says `----- เข้า PrepareCT1R181Action -----` (`:22`) — copy-paste from CT1R181, same in CL1R022.

| criterion | property | maxlength | LOV / filter |
|---|---|---|---|
| `Sale Agency :` | `saleAgency` / `saleAgencyName` | 5 | `businessPlaceLov` filtered `bp_code in ('36400','36500','36600','36700')` |
| `Post Agency :` | `postAgency` / `postAgencyName` | 5 | same filter |
| `ฝ่ายบริหารชุมชน :` | `baCode` / `baNameTh` | 4 | `CLBusinessAreaLov` |
| `กองบริหารชุมชน :` | `deptCode` / `deptName` | 5 | `CLDepartmentPlaceLov` |
| `สำนักงานเคหะชุมชน :` | `bpCode` / `bpName` | 5 | `CLBusinessPlacePerDeptLov` filtered to the same four `bp_code` |
| ` โครงการ :` | `projCode` / `projName` / `projId` | 6 | `cl1r021ProjLov` = `project2Lov` with `a.bp_code = b.bp_code` |

Parameters actually set (`CL1R021frm.jsp:49-58`): `promptp_ba_code`, `promptp_bp_code`, `promptp_dept_code`, `promptp_proj_id`, `promptp_saleAgency`, `promptp_postAgency`, plus `promptp_user_name`. Nine further hidden `promptp_*` fields are declared but never filled: `flag`, `contract_type_code`, `contract_no`, `ct_status_code`, `cust_status_code`, `st_date`, `end_date`, `contract_type_name`, `sendType` (`:97-112`) — leftovers of the CT report it was cloned from; they reach the `.rpt` as empty strings. `validateForm()` has its only check (`contractTypeCode` required) commented out (`:69-75`).
The four hardcoded `bp_code` values `36400 / 36500 / 36600 / 36700` are the **ฝ่าย บข. sales units** and appear again in CL1R022 and in CL3I010_2's auto-message U-2 (§4.3) — a hardcoded organisational fact the migration must not lose.

### 5.4 CL1R022 — รายงานข้อมูลโครงการยกเลิก/ปรับลดหน่วย

`PrepareCL1R022Action.java` (128), `CL1R022frm.jsp` (8.5 KB). Form bean `struts-config-cl.xml:1390+`, mappings `:1884-1889`.
Identical to CL1R021 minus **Post Agency**: criteria are `saleAgency`, `baCode`, `deptCode`, `bpCode`, `projCode`, same LOVs and the same four hardcoded `bp_code`s; project LOV key is `cl1r022ProjLov`. Same unused `promptp_*` block, same commented-out `validateForm` check, same wrong log line.
Business link: this is the reporting counterpart of **CL1I022** (บันทึกข้อมูลโครงการยกเลิก/ปรับลดหน่วย, group B) and of **CL5I040** (§3) — the screens that write `CL_CANCEL_PROJ` and `CL_STOCK_ITEM.DELETE_FLAG`. The report's real content is in the `.rpt`, so whether it reads `CL_CANCEL_PROJ`, `CL_STOCK_ITEM.DELETE_FLAG`, or both, cannot be answered from this repo → part of OQ-D6.

### 5.5 CL1R051 — รายงานบัญชีธนาคาร การเคหะ

`PrepareCL1R051Action.java` (95), `CL1R051frm.jsp` (9.4 KB). Form bean `struts-config-cl.xml:1562-1584`, mapping `:1913-1914`. The reporting counterpart of **CL1I051** (group C, §4 of `04_group_c_bank_payment.md`); its error log text still says `prepareCL1I051` (`:41, 55, 68`).

| criterion (verbatim) | property | maxlength | LOV / values |
|---|---|---|---|
| `อนุมัติตั้งแต่วันที่ :` / ` ถึงวันที่ :` | `stDateAccept` / `enDateAccept` | — | date pickers |
| `ยกเลิกตั้งแต่วันที่ :` / ` ถึงวันที่ :` | `stDateClose` / `enDateClose` | — | date pickers |
| ธนาคาร | `bankCode` / `bankName` | 4 | `bankLov` (reads `CL_BANK`) |
| สาขา | `bankBrCode` / `bankBrName` | 5 | `bankBrLov`; `กรุณาใส่ข้อมูลธนาคารก่อน` if bank empty (`:34`) |
| วัตถุประสงค์ | `purposeType` / `purposeTypeName` | 5 | `bankPurposeLov` (reads `PM_PURPOSE_ACC_OPEN`) |
| `ประเภทบัญชี :` (required) | `bankType` radio, default `A` | — | `A` ทั้งหมด · `S` ออมทรัพย์ · `C` กระแส · `T` ฝากประจำ |
| `สถานะบัญชี :` (required) | `status` radio, default `3` | — | `1` ใช้งาน · `2` ยกเลิก · `3` ทั้งหมด |
| `แสดงรายงาน :` (required) | `reportType` radio, default `1` | — | `1` ทะเบียนควบคุมเงินฝากธนาคารของ กคช. · `2` ทะเบียนควบคุมบัญชีเงินสดย่อยของ กคช. · `3` ส่ง ทส. สร้างข้อมูล |

`reportType` picks the `.rpt`: `1 → CL1R051`, `2 → CL1R051_1`, `3 → CL1R051_2` (`:138-146`). Defaults are set server-side in `PrepareCL1R051Action.java:82-84` (`bankType='A'`, `status='3'`, `reportType='1'`).
The `bankType` and `status` code sets match `PM_MAPPING_BANK.BANK_TYPE` and `PM_MAPPING_BANK.STATUS` from step 4 §5.2 exactly, except that `A`/`3` are report-only "all" values — confirming the report reads the same PM table CL1I051 writes.
**Three leftover debug alerts fire on every submit** (`CL1R051frm.jsp:135-137`):
```javascript
alert(document.forms[0].promptp_status.value);
alert(document.forms[0].promptp_purposeType.value );
alert(document.forms[0].promptp_bankType.value );
```
Users must dismiss three popups before the report opens. This is live in the deployed JSP — the most visible cosmetic defect in group D and a definite fix for the migration.
Both date ranges are optional and each is converted only when its **start** date is non-empty (`:75, 88`); an end-date-only range is silently dropped. Parameters: `promptp_bankCode`, `promptp_bankBrCode`, `promptp_purposeType`, `promptp_status`, `promptp_bankType`, `promptp_st_date`, `promptp_end_date`, `promptp_st_date_c`, `promptp_end_date_c`, `promptp_userName`.
Form-bean fields never used by the JSP: `bankTypeD`, `bankTypeName`, `bankStatus`, `bankAccId`, `acceptDate`, `closeDate`, `statusD` (`struts-config-cl.xml:1569-1580`) — copied from `CL1I051Form`.

---

## 6. testLOV — ทดสอบ LOV ตัวใหม่

Files: `TestLOVAction.java` (37), `PrepareTestLOVAction.java` (~230); `TestLOV.jsp`, `TestLOVfrm.jsp` (25 KB). Mappings `struts-config-cl.xml:1776-1777`, form bean `:1031-1065`. Menu `cl_menu.xml:91-94`.
Both classes extend the framework's `FWAction`, **not `NhaAction`** — the only CL screens that do (with TestWord), so they inherit none of the NHA message/exception handling.

Confirmed from source: this is a **pure LOV harness with no persistence**. `PrepareTestLOVAction` registers 15 LOVs and nothing else:
`lovProv` (`provinceLov`, filter `AMP_CODE='00'`) · `lovAmp` (`amphurLov`, `AMP_CODE!='00'`) · `lovTitle` (`titleLov`) · `lovProj` (`projLov`) · `lovModel1` (`modelLov`) · `lovModel2` (`modelTestlovOnProj`, `cpi.MODEL_CODE = cm.MODEL_CODE`) · `lovModel3` (`modelLov3`, `A.MODEL_CODE = B.MODEL_CODE`) · `lovModel4` (`modelLov4`, `csi.MODEL_CODE = cm.MODEL_CODE`) · `lovSubModel1` (`subModelLov1`) · `lovSubModel2` (`subModelLov2`) · `lovSubModel3` (`subModel3Lov`) · `lovSubModel4` (`subModel4Lov`) · `lovAccount` (`accountLov`) · `lovPlanHouseId` (`houseIdLov`) (`PrepareTestLOVAction.java:33-217`).
The form bean holds only the paired code/name fields for those LOVs plus `programID`/`button1` (`struts-config-cl.xml:1032-1064`) — **no table, no date, no save flag**. `TestLOVfrm.jsp` renders one row per LOV: a text field, a `callLov(...)` button and a ยกเลิกค่าที่เคยค้นหา button calling `clearText('<lovName>')`. There is **no save/submit button of any kind**.
`TestLOVAction` (`:20-35`) handles a single `button1 = "test"` by forwarding to `/nha/pc/prepareTestLOV.do` — a path that **exists nowhere**: the only `prepareTestLOV` mapping in the whole application is CL's own (`struts-config-cl.xml:1776`), there is no `nha/pc/*TestLOV*` action, JSP or config entry, and no control in `TestLOVfrm.jsp` ever submits `'test'`. So the branch is unreachable and would 404 if it were reached.
Conclusion for the module doc: live menu entry, **no business table, no write path, no business rule** — verified from source, not inferred. Whether to carry it into the migrated system is a user decision → OQ-D7.

## 7. test_ออก_Microsoft_Word — NOT a Word export; a developer scratch page that posts to SAP

Files: `TestWordAction.java` (151); `TestWord.jsp`, `TestWordfrm.jsp` (15 KB). Mapping `struts-config-cl.xml:1778-1780`, form bean `:1068+`. Menu `cl_menu.xml:100-104`, `<name>test_ออก_Microsoft_Word</name>`, `<link>nha/cl/testWord.do</link>`.
**The menu `<value>` is `ทดสอบ LOV ตัวใหม่`** — a copy-paste of testLOV's label (`cl_menu.xml:93` vs `:103`); the `<name>` is what identifies the page.

**Correction to the screen's name itself: the page produces no Microsoft Word document.** Nothing in `TestWordAction.java` or `TestWordfrm.jsp` writes a `.doc`, sets a Word content type or touches any document library. The `_ออก_Microsoft_Word` in the menu `<name>` describes an intent that is not in the code. What the page actually does, from source:

**Visible controls** (`TestWordfrm.jsp:81-100`): a text field `contractId` (maxlength 20), a button **ประมวล** → `submitForm('process')`, a grid `testTable`, a date `testDate`, a text field `Address` labelled `บาท`, and a button captioned **บันทึก** → `submitForm('save')`. Lines 130-244 are an inert copy-paste of a PM cashier screen (ประจำวันที่ / จุดรับชำระ / ประมวลผลนำเข้า Text File / ประมวลผลลบข้อมูล) whose properties are not in `TestWordForm`.

**ประมวล → `proc` (`TestWordAction.java:131-149`) runs the real บันทึกขาย batch on a typed contract id:**
```java
String contractId = (String)form.get("contractId");
ProcessHpSaleUtils p = ProcessHpSaleUtils.getInstance();
p.processHpSaleCheckOverPrinciple(Integer.parseInt(contractId), user.getUserID());   // :138
… handleException(..., "ประมวลผลเรียบร้อยแล้ว", null);
```
`ProcessHpSaleUtils.processHpSaleCheckOverPrinciple` is documented `บันทึกขายปกติ เงินต้นครบ % รายสัญญา` (`ProcessHpSaleUtils.java:38-48`) and delegates to the same `processHpSale` the **AutoProcess batch** uses (`:62-68`). So any user who can open this menu entry can run the sale-posting process for an arbitrary contract id. On failure the message is `เกิดข้อผิดพลาดในการบันทึกขาย <exception>`.

**บันทึก (and in fact any button1 other than `process`) → `fwSave` (`:98-129`) posts a live, committed SAP goods movement:**
```java
BapiGoodsmvtCreateBapiBean bean = pmlocal.testUpdateBapiInsertBAPI_GOODSMVT_CREATE(null,null,null,null,null,"982",null,null);   // :105
```
`PMCtrlBean.testUpdateBapiInsertBAPI_GOODSMVT_CREATE:4322-4370` **ignores every argument** and hardcodes the movement:
```java
goodsmvtItemRowBean.setMaterial("I48007042100100027");  setPlant("1000");  setStgeLoc("1001");
setMoveType("982");  setEntryQnt(1.0);  setEntryUom("UNI");  setMoveReas("0001");
cld.set(2005, 9, 25);   // :4337  — Calendar months are 0-based, so this is 25 Oct 2005, not 25 Sep
ProxyProcessSapBean pb = new ProxyProcessSapBean();
pb.connectSap();  Object obj = pb.executeSap(bean);  pb.commitSap();  pb.disConnectSap();   // :4357-4361
```
It is `commitSap()`-ed, so it is a real posting against a fixed material in whatever SAP client the app is connected to. `execute` at `:42-45` routes **any** non-`process` button here, and `fwSave` returns `null`, after which `execute` continues.
`execute` then always throws: `beax` is declared null at `:51` with its assignment loop commented out (`:52-54`), so `beax.getBapiExportBean().getAddress()` at `:57` is a guaranteed NPE, swallowed by `catch(Exception ex){ log.debug(ex); }` at `:60-62`. The page therefore renders with an empty `Address`, and the user sees nothing wrong — but `fwSave`'s SAP posting has already happened before the NPE.

**Consequence:** this page belongs in the module doc's risk section next to CL1I050's `DELETE FROM CL_BANK` (step 4 §1.3) and testBapi (§8), not in a "harmless test screens" bucket. It is exactly the case CLAUDE.md's `test*` rule warns about — the name says test, the code posts.
→ Open Question **OQ-D8** (revised): `test_ออก_Microsoft_Word` is mislabelled in the menu, produces no Word document, runs the บันทึกขาย process on any contract id and posts a hardcoded SAP goods movement. Who can reach it, has it ever been used deliberately, and can it be deleted outright rather than migrated?

## 8. testBapi — the SAP BAPI test console (bounded depth, see §0.1)

Menu entry `<name>Bapi</name>`, `<value>ทดสอบข้อมูล</value>`, `<link>nha/testBapi/Bapi.do</link>` (`cl_menu.xml:95-99`). Code sits under `nhaWEB/src/nha/testBapi/{action,bean,process}` (39 action classes) and `nhaWEB/WebContent/nha/testBapi/`, wired by **`struts-config-bapi.xml`** (37 `<action>` paths) — outside `nha/cl` entirely and outside the CL struts config. It is CL only by menu placement.

`Bapi.jsp` is a launcher listing one link per BAPI; each opens its own `Bapi<Name>.jsp` + `Bapi<Name>frm.jsp` pair. There are **34 sub-pages** plus the launcher. Each sub-page is a raw parameter form that invokes the BAPI through the very same `bapiUtil.*` / `CallBapi*` classes the production screens use (`CallBapiZar`, `CallBapiZap`, `CallBapiYmm`, `CallBapiGoodSmvt`, `CallBapiZgl`, `CallBapiZpa`, `CallBapiZps`) — i.e. against the same SAP destination, not a stub.

**Classification of all 34 sub-pages. The load-bearing column is read vs WRITE-to-SAP.** Thai descriptions are copied verbatim from the javadoc of the corresponding `CallBapi*` method.

| sub-page | BAPI | description (verbatim from source) | effect on SAP |
|---|---|---|---|
| `BapiClafClassificationOfObjects` | `BAPI_CLAF_CLASSIFICATION_OF_OBJECTS` | (`CallBapiClaf.java:27`) | read |
| `BapiGoodsmvtGetItems` | `BAPI_GOODSMVT_GETITEMS` | — (`CallBapiGoodSmvt.java:292`) | read |
| **`BapiGoodsmvtCreate`** | `BAPI_GOODSMVT_CREATE` | — (`CallBapiGoodSmvt.java:33, 41`) | **WRITE — posts a goods movement** |
| **`BapiGoodsmvtCancel`** | `BAPI_GOODSMVT_CANCEL` | — (`CallBapiGoodSmvt.java:419`) | **WRITE — reverses a material document** |
| `BapiYarI029` | `BAPI_YAR_I_029` | แสดงข้อมูลรหัสศูนย์กำไร | read |
| `BapiYarI032` | `BAPI_YAR_I_032` | แสดงข้อมูลรหัสศูนย์ต้นทุน | read |
| `BapiYmmI002` | `BAPI_YMM_I_002` | ค้นหาข้อมูลเจ้าหนี้ *(used by CL5I030 as the stock check, §2.4)* | read |
| **`BapiYmmI004`** | `BAPI_YMM_I_004` | `update status, transferor, transfer date of material(classification)` | **WRITE — changes material classification** |
| `BapiYmmI008` | `BAPI_YMM_I_008` | แสดงเลขที่บ้าน | read |
| `BapiYmmI009` | `BAPI_YMM_I_009` | ข้อมูลแหล่งเงินที่ใช้ซื้อคืนบ้านจากการค้ำประกัน | read |
| **`BapiYmmI010`** | `BAPI_YMM_I_010` | สร้างรายการสินค้าประเภทจัดประโยชน์ | **WRITE — creates a material** |
| **`BapiYmmI011`** | `BAPI_YMM_I_011` | `Block Stock กรณีจองระบุบ้าน และ คืน Stock กรณีที่จองแล้วไม่มาทำสัญญา` | **WRITE — blocks / releases stock** |
| `BapiZapI002` | `BAPI_ZAP_I_002` | ค้นหาข้อมูลเจ้าหนี้ | read |
| `BapiZapI004` | `BAPI_ZAP_I_004` | ข้อมูลธนาคาร *(the source CL1I050 Refresh wipes and reloads `CL_BANK` from)* | read |
| `BapiZapI006` | `BAPI_ZAP_I_006` | แสดง open item ของเจ้าหนี้ | read |
| **`BapiZarI001`** | `BAPI_ZAR_I_001` | เพิ่มข้อมูลลูกหนี้ *(the call CL4I010 makes, §1.4)* | **WRITE — creates a customer** |
| **`BapiZarI002`** | `BAPI_ZAR_I_002` | `update  customer` | **WRITE** |
| **`BapiZarI003`** | `BAPI_ZAR_I_003` | `Update สถานะลูกหนี้` | **WRITE** |
| **`BapiZarI004`** | `BAPI_ZAR_I_004` | สร้างรายการเงินมัดจำ | **WRITE — accounting document** |
| **`BapiZarI005`** | `BAPI_ZAR_I_005` | `บันทึกบัญชีรับชำระ` | **WRITE — posts a receipt** |
| **`BapiZarI008`** | `BAPI_ZAR_I_008` | สร้างรายการลูกหนี้ยังไม่ถึงกำหนดชำระ | **WRITE** |
| **`BapiZarI009`** | `BAPI_ZAR_I_009` | สร้างรายการเงิน due ถึงกำหนดชำระ | **WRITE** |
| `BapiZarI011` | `BAPI_ZAR_I_011` | แสดง open item ของลูกหนี้ | read |
| **`BapiZarI016`** | `BAPI_ZAR_I_016` | `Reverse รายการบันทึกบัญชี (การยกเลิกรายการที่ชำระ ภายในวันเดียวกัน)` | **WRITE — reverses a posting** |
| `BapiZarI022` | `BAPI_ZAR_I_022` | ยอดค้างชำระ / ค่าปรับ | read |
| `BapiZarI023` | `BAPI_ZAR_I_023` | ยอดค้างชำระ / ค่าปรับ (FE-SAP) | read |
| `BapiZarI024` | `BAPI_ZAR_I_024` | *(no javadoc — `CallBapiZar.java:1982`)* | unclassified — see below |
| `BapiZarI027` | `BAPI_ZAR_I_027` | ค้นหาข้อมูลลูกหนี้ และแสดงผลข้อมูลลูกหนี้ | read |
| **`BapiZarI030`** | `BAPI_ZAR_I_030` | หักรายการชำระเงินล่วงหน้า | **WRITE** |
| **`BapiZarI034`** | `BAPI_ZAR_I_034` | `Clear Line Item รายการบันทึกบัญชีฝั่ง Credit ที่มี Special_GL = 'AB'/'Y'` | **WRITE — clears line items** |
| `BapiZglI002` | `BAPI_ZGL_I_002` | ข้อมูลรหัสบัญชี | read |
| `BapiZglI003` | `BAPI_ZGL_I_003` | แสดง open item ของ GL | read |
| `BapiZpaI002` | `BAPI_ZPA_I_002` | *(no javadoc — `CallBapiZpa.java`)* | unclassified — see below |
| `BapiZpsI004` | `BAPI_ZPS_I_004` | ข้อมูลโครงการ | read |

**The finding:** at least **15 of the 34 sub-pages post to SAP**, including creating customers, posting and reversing receipts, clearing line items, creating materials, and blocking/releasing stock — from a page reachable from the production menu under the label ทดสอบข้อมูล. `BapiGoodsmvtCreate` / `BapiGoodsmvtCancel` make the same posting CL5I030 makes (§2.5) but **without any of its guards** (`mat_type='ZREN'`, the `BAPI_YMM_I_002` stock check, and the matching `CL_STOCK_ITEM.STOCK_STATUS` update), so using them leaves Oracle and SAP out of step by construction. `BapiZarI005` / `BapiZarI016` do the same for cash receipts. This belongs in the risk section of the module doc alongside CL1I050's `DELETE FROM CL_BANK`.

**Verified live, not gutted.** The group-C precedent (CL1I050_1 looked like a save screen but every EJB call was commented out and replaced by `null`) does not apply here: `BapiGoodsmvtCreateAction.fwProcess:42-69` reads ten form fields and calls `CallBapiGoodSmvt.getDataBapiGoodsmvtCreate(...)` at `:64`, then displays the returned `MATERIALDOCUMENT` / `MATDOCUMENTYEAR` and the message `ทำการติดต่อกับ sap ได้เรียบร้อยแล้ว` (`:65-69`). Spot-checks of the other write-classified actions are equally live — `BapiZarI005Action.java:132`, `BapiZarI001Action.java:164, 176`, `BapiYmmI011Action.java:76`.

Two pages (`BapiZarI024`, `BapiZpaI002`) have no javadoc; classifying them needs a read of the BAPI import/export structures and is left open rather than guessed.

→ Open Question **OQ-D9**: who can reach this menu entry in production today, is it pointed at the live SAP client, and should it exist at all in the migrated system?
The table above is a **classification, not a per-page specification** — field-level tracing of each sub-page is out of scope for the module doc (§0.1). Step 10 must present it as such.

---

## 9. Summary tables

### 9.1 Screen → tables → consumers

| screen | writes | reads | who consumes the result |
|---|---|---|---|
| CL3I010 (+_1) | `CL_ALERT_MESSAGE` (I / U / **physical delete**) | `CL_ALERT_MESSAGE` | CL3I010_2 popup → **every logged-in user of every module** |
| CL3I010_2 | — | `CL_ALERT_MESSAGE` + ~27 CT/CL/PM tables & views | the user seeing the popup |
| CL4I010 | **`CT_CONTRACT.CUST_CODE`** (module CT), `CT_DUE_LOG`, `D:/ct_offline_messages/create_cust_error.txt`, **SAP customer master** | `CT_CONTRACT`, `CL_PROJECT`, `CL_MODEL`, `CL_LOCATION`, `CL_TITLE`, `CT_CONTRACT_HP`, `CT_DUE_LOG` | every CT/PM/DM process that keys on `CUST_CODE`; SAP AR |
| CL5I030 | **`CL_STOCK_ITEM.STOCK_STATUS`** (0/1), **SAP goods movement 343/344** | `CL_STOCK_ITEM`, `CT_CONTRACT`, `CT_LEASE_ITEM` | RE booking, CT contract creation, PC, OD, 6 batch jobs; SAP MM |
| CL5I040 | **`CL_STOCK_ITEM.DELETE_FLAG='Y'`, `LAST_DATE`** | `CL_STOCK_ITEM` + 7 CT/CL tables | same set; also creates the duplicate-natural-key twins |
| CL1R010 / CL1R021 / CL1R022 / CL1R051 | — (criteria only) | — (SQL lives in the `.rpt` on the report server) | printed report |
| testLOV | — | LOV tables only (15 LOVs) | developers — no write path |
| **test_ออก_Microsoft_Word** | **SAP goods movement (hardcoded material, move type 982, committed)**; runs `ProcessHpSaleUtils.processHpSale` (บันทึกขาย) on a typed `contractId` | `CT_CONTRACT` and everything `processHpSale` touches | SAP MM + whatever บันทึกขาย writes — **no Word document is produced** |
| testBapi | **SAP directly** (15+ posting BAPIs) | SAP | SAP — bypasses every Oracle-side guard |

### 9.2 Code tables (verbatim)

| column / value | meaning | source |
|---|---|---|
| `CL_STOCK_ITEM.STOCK_STATUS = 0` | บ้านว่าง พร้อมขาย (CL5I030 label ว่าง; CL5I040 label ว่างพร้อมขาย) | `CL5I030Action.java:114`, `CLQueryUtils.java:3186, 3311` |
| `… = 1` | บ้านไม่ว่าง มีการเช่า หรือ จอง (CL5I030 label จอง/เช่า; CL5I040 label ไม่ว่าง) | same |
| `… = 2` | บ้านมีตัด stock / ตัดสต๊อค — CL5I030 refuses both directions | `CL5I030Action.java:106-108, 187-195` |
| `… = 3` | บ้านมีการปรับปรุง; labelled **ซ่อมปรับปรุง** by CL5I030 and **ว่างไม่พร้อมขาย** by CL5I040; excluded from the dropdown | `CLQueryUtils.java:3152, 3186, 3311` |
| `CL_STOCK_ITEM.DELETE_FLAG = 'Y'` | ปรับลดหน่วย / ยกเลิก stock (soft delete, set only by CL5I040 among CL screens) | `CLQueryUtils.java:3369` |
| SAP `MOVE_TYPE = 344` | ว่าง → จอง/เช่า | `CL5I030Action.java:122` |
| SAP `MOVE_TYPE = 343` | จอง/เช่า → ว่าง | `CL5I030Action.java:141` |
| SAP `GM_CODE = CODE_04`, `ENTRY_UOM='UNI'`, `ENTRY_QNT=1` | fixed for every CL5I030 movement | `CL5I030Action.java:212, 236-237` |
| `baCode 1000..1007 → STGE_LOC 1003/1101/1201/1301/1401/1501/1601/1701` | hardcoded plant → storage location | `CL5I030Action.java:216-232` |
| `CT_DUE_LOG.DUE_TYPE='E'`, `SAVE_FLAG='I'` | error row written when a CL4I010 SAP call fails | `CTcallBapiZar.java:178-179, 327-328` |
| `PYMNT_TRMS='ZR01'` | hardcoded payment terms sent to SAP for every customer | `CTcallBapiZar.java:148, 262` |
| `GROUP_KEY='2001'` | เช่าซื้อเอื้ออาทร customers | `CTcallBapiZar.java:168, 287` |
| `getDebtType`: `21/22/27/75→20`, `51/53/56→50`, `61→60`, `71/74→70`, `91→10` | contract type → SAP debtor type | `CTcallBapiZar.java:56-70` |
| `CONTRACT_TYPE_CODE 30 / 40` | ที่ดินแปลงใหญ่ / ที่ดินแปลงย่อย — `HOUSE_MODEL` null, `MATERIAL_NO = PROJ_CODE+HOUSE_NO_STD` | `CTcallBapiZar.java:97, 218, 277` |
| `substr(contract_no,7,2)='04'` | สัญญาเช่าเหมา — the contract class CL5I030 operates on | `CLQueryUtils.java:3198, 3207` |
| `bp_code in ('36400','36500','36600','36700')` | หน่วยงานขาย ฝ่าย บข. — hardcoded in CL1R021, CL1R022 and CL3I010_2 | `PrepareCL1R021Action.java:81, 95, 109`, `CLQueryUtils.java:433` |
| `CL_ALERT_MESSAGE.AUTHOR='ระบบอัตโนมัติ'`, `SEQ=0` | the three system-generated messages, not stored rows | `CLQueryUtils.java:357, 413, 449` |
| report `bankType` `A/S/C/T`, `status` `1/2/3` | ทั้งหมด/ออมทรัพย์/กระแส/ฝากประจำ · ใช้งาน/ยกเลิก/ทั้งหมด | `CL1R051frm.jsp:245-256` |

### 9.3 Commented-out logic inventory (group D)

| # | what it did | remark / date | file:line | business consequence |
|---|---|---|---|---|
| D-1 | `RECtrlLocal.updateAddressReCustBook` after a SAP customer create/update | `ตาม Update ข้อมุลลูกค้าในตาราง RE_CUST_BOOK / mod by wOr / 10/10/2006 / ไม่ Update แล้ว จึงเอาออก` | `CTcallBapiZar.java:312-320` | since 2006 the RE booking address is never re-synced from the contract |
| D-2 | `CT_DUE_LOG` error row for a failed `BAPI_ZAR_I_001` **create** | none | `CTcallBapiZar.java:292, 298-309` | create failures leave no DB trace; the contract keeps no `CUST_CODE` while SAP may already hold the customer |
| D-3 | `deleteOldAlertMessage()` purge on save | `user ให้ยกเลิกเมทรอด deleteOldAlertMessage แก้โดย apiwich.s 9/11/2560` | `CL3I010_1Action.java:253-254` | `CL_ALERT_MESSAGE` has grown unbounded since 2017-11-09 |
| D-4 | `CT_DUE_LOG` error row for a failed `BAPI_GOODSMVT_CREATE` | none | `CL5I030Action.java:243-250` | SAP posting failures are log-only; `INCtrlLocal inLocal` at `:209` is now dead |
| D-5 | CL4I010 configurable output path (`resources.file` key `file_offline`) | none | `CL4I010Action.java:18-19` | the error file path is hardcoded to `D:/ct_offline_messages/` |
| D-6 | CL4I010 project/แบบบ้าน LOVs + `mapLovCT3I130` (filter `PROJ_ID in (select … from CT_CONTRACT_OFF_LINE06)`) | none | `PrepareCL4I010Action.java:25, 37-82`; `CL4I010frm.jsp:138-158` | the screen lost its project scoping and now runs on free-text SQL only |
| D-7 | CL3I010 "ไม่สามารถค้นหา Alert Message ได้" alert + the `noDataMessage` label | none | `CL3I010Action.java:133`; `CL3I010Frm.jsp:74-80` | an empty search shows nothing at all |
| D-8 | CL3I010_1 `fwUpdate` / `fwQuery` / `executeAlertMessageTable`; CL3I010_2 `fwQuery` | none | `CL3I010_1Action.java:91-108, 134-147, 301-316`; `CL3I010_2Action.java:68-81` | skeleton leftovers; `CL3I010_2` has no working action method at all |
| D-9 | CL3I010_2 **ตกลง / close button** | none | `CL3I010_2Frm.jsp:86-90` | the popup can only be closed by the window chrome, and the `onload` focus targets the removed button |
| D-10 | `alertmessage.jsp` `if(count > 0)` guard on first display | none | `alertmessage.jsp:8, 28` | the popup opens once per session even with zero messages; the COUNT query result is discarded |
| D-11 | CL1R010 แบบบ้าน + บ้านเลขที่ criteria and the `เอื้ออาทร` / `เคหะชุมชน` radios | none | `CL1R010frm.jsp:184-220`; `:65-66, 111-112`, `:316-343`; `PrepareCL1R010Action.java:95-120` | the ตรวจนับสินค้า report cannot be narrowed below project level |
| D-12 | CL1R010 / CL1R021 / CL1R022 `validateForm()` required-field checks | none | `CL1R010frm.jsp:33-37`; `CL1R021frm.jsp:69-75`; `CL1R022frm.jsp` (same block) | all three reports can be run with no filter at all |
| D-13 | the two `SUBSTR(BP_CODE,…)`-filtered หน่วยงาน LOVs, replaced by dedicated LOVs | `// modified by kachen; on 14-Jul-2009` | `PrepareCL1R010Action.java:55, 71`; `PrepareCL1R021Action.java:63, 79`; `PrepareCL1R022Action.java:63, 79` | historical; the dedicated LOVs are authoritative |
| D-14 | CL3I010_2 auto-message U-4 (CT3I301 / FB60 notice to `36400-36700`) | none | `CLQueryUtils.java:436-440` | one of four system notices is switched off |
| D-15 | TestWord: the `pmlocal.gryTestWork` call, the loop that populates `beax`, and `testTable.setRows(test[0])` | none | `TestWordAction.java:47, 50, 52-54` | `beax` stays null, so `execute` NPEs at `:57` on every request — after `fwSave` has already posted to SAP |
| D-16 | `testUpdateBapiInsertBAPI_GOODSMVT_CREATE`: the parameter-driven `setMaterial/setPlant/setStgeLoc/setMoveType/setEntryQnt/setEntryUom` block, replaced by hardcoded literals | none | `PMCtrlBean.java:4341-4347` vs `:4348-4354` | the method ignores its arguments entirely and always posts the same movement |

### 9.4 Open questions (group D)

- **OQ-D1** — CL5I030's status dropdown is built once at server start from `distinct` values joined `ct.model_id = sti.model_code` / `ct.sub_model_id = sti.sub_model_code` (id vs code columns). Does that query return rows in production? If it returns nothing the screen is unusable and nobody would see an error. Needs one live run.
- **OQ-D2** — CL5I030's plant→storage-location map is hardcoded to `baCode` 1000-1007 (`CL5I030Action.java:216-232`). Are there business units outside that range today? Any such unit posts to SAP with a null storage location.
- **OQ-D3** — CL3I010_1 merges date + time with `Calendar.HOUR` (12-hour field) set from `HOUR_OF_DAY` (`:192, 206`). Confirm against real `CL_ALERT_MESSAGE` rows whether afternoon start/stop times were stored correctly.
- **OQ-D4** — CL3I010_2 slices `bpCode` with `substring(2,5)` / `(3,5)` / `(4,5)` without a null or length check, and one branch compares a 1-character substring with `"00"` (always unequal). What is the real `BP_CODE` format, and which users hit which branch?
- **OQ-D5** — the re-trigger path in `alertmessage.jsp:44, 49` posts to `/prepareCL3I010_2.do`, missing the `/nha/cl` prefix used at `:16, 21`. Confirm that users who already saw the popup this session get a 404 instead of a newly published message. If so this is a live production defect and the migration must not reproduce it.
- **OQ-D6** — the four `CL1R*` reports have no SQL in the repo; the `.rpt` files live on the report server. Which tables and filters do they actually use, and do they depend on parameters the current forms no longer send (D-11, D-12)? Compare against the RE1R150/160 precedent where a dropped filter table made the migrated reports come back empty.
- **OQ-D7** — `testLOV` is verified to be a pure LOV harness (15 LOVs, no table, no save). Is it still needed as a live menu entry, or should it be dropped? Note its one action branch forwards to `/nha/pc/prepareTestLOV.do`, which does not exist anywhere in the application.
- **OQ-D8** — `test_ออก_Microsoft_Word` produces **no Word document at all** (§7). Its ประมวล button runs the บันทึกขาย process (`ProcessHpSaleUtils.processHpSaleCheckOverPrinciple`) on any typed contract id, and its บันทึก button — in fact any button other than ประมวล — posts a **hardcoded, committed SAP goods movement** (material `I48007042100100027`, move type `982`). Its menu label is a copy-paste of testLOV's. Who can reach it, has it ever been used deliberately, and can it be deleted outright rather than migrated?
- **OQ-D9** — testBapi: at least 15 of its 34 pages post to SAP (create customer, post/reverse receipts, clear line items, create material, block/release stock, post/reverse goods movements). Who can reach the menu entry today, which SAP client does it target, and should it survive the migration?
- **OQ-D10** — CL4I010: the `เงื่อนไขเพิ่มเติม(sql)` field is concatenated into the WHERE clause of the query that decides which contracts get posted to SAP. Who is allowed to use this screen, and what is the intended replacement (a fixed set of filters, or an approval step)?
- **OQ-D11** — CL4I010's contract-status guard in CL5I030-style form does not exist at all: any contract without `CUST_CODE` in the selected set is posted. Should `CT_STATUS_CODE = 'A02'` (ยกเลิก) contracts be excluded?
- **OQ-D12** — CL5I030's `0 → 1` guard `(!ctStatusCode.equals("A01") || !ctStatusCode.equals("A03") || !ctStatusCode.equals("A05"))` is a tautology and `ctStatusCode` is null on most paths. What was the intended rule — allow only `A01/A03/A05`, or block them?
- **OQ-D13** — `'A03 '` with a trailing space in `queryStatusHouseListCl` (`CLQueryUtils.java:3208, 3211`) vs `'A03'` in CL5I040 (`:3315`). Confirm on live data whether `CT_STATUS_CODE` rows with `A03` are being missed by CL5I030's NOT IN, i.e. whether houses under ติดตามหนี้ contracts are offered as ว่าง.
- **OQ-D14** — CL5I040 opens one pooled connection per ticked row and never closes it (`CLQueryUtils.java:3372, 3381`). Has the screen caused connection-pool exhaustion in production? It bounds how many units may be cancelled at once.

### 9.5 Carry-forward

- **Step 6 (data model)**: new tables from this step — `CL_ALERT_MESSAGE` (`SEQ` PK via `getNextRunningNo`, `MESSAGE`, `AUTHOR`, `START_DATE`, `STOP_DATE`, `USER_ID`, `LAST_DATE`; no `PROGRAMID` despite `countCurrentAlertMessage(String)`), `CT_DUE_LOG`, `CT_LEASE_ITEM`, `CT_CONTRACT_TYPE1`, `CT_DOC_TRANSFER`, `CT_STATUS`, `CUST_STATUS`, `CL_TITLE`, plus the views `V_CL_PROJECT`, `V_CL_PROJ_TYPE`, `V_CONTRACT_LEASE`. `CL_STOCK_ITEM` gains two confirmed writers (`STOCK_STATUS`, `DELETE_FLAG`).
  **Write-path taxonomy update**: group D adds no sixth path but supplies the clearest instance of path (e) — `CL3I010Action.fwDelete:66-90` wraps an **EJB** call in a web-tier `UserTransaction` with `rollback()`. It also falsifies the "CL0I030 is the only physical delete" claim a second time: `CLCtrlBean.saveAlertMessage:2049` calls `local.remove()` on `CL_ALERT_MESSAGE`. And it is the **only** place in CL where `sessionContext.setRollbackOnly()` is called (`CLCtrlBean.java:2018`) — a real exception to step 4 §0.2.
- **Step 7 (cross-module)**: outbound edges to record — CL4I010 → **`CT_CONTRACT.CUST_CODE`** + SAP customer master (guards in §1.6); CL5I030 → `CL_STOCK_ITEM.STOCK_STATUS` + SAP goods movement; CL5I040 → `CL_STOCK_ITEM.DELETE_FLAG`; CL3I010 → every user of every module. Inbound: CL3I010_2 reads ~27 CT/PM tables and views to build its three auto-messages, making the CL popup dependent on CT's data model — the module's largest *inbound* dependency. Also record that **CL does not own `CL_STOCK_ITEM.STOCK_STATUS`**: CT (4 sites), OD (1), PC (2) and six batch classes write it too (§3.5), so a CL5I030 correction can be overwritten by batch at any time.
- **Step 8 (state model)**: `CL_STOCK_ITEM.STOCK_STATUS` is the strongest candidate found so far — it has four defined values, an explicit (if broken) transition table in CL5I030 §2.4, and a matching SAP movement per transition. But CL is only one of many writers, and CL5I030 implements just two of the twelve possible transitions. Recommend modelling it as a **state diagram annotated with who may perform each transition**, marking `0↔2` as explicitly refused and `3` as unreachable from the UI. `CL_ALERT_MESSAGE` has no status column (its lifecycle is `START_DATE`/`STOP_DATE`).
- **Step 9 (diagrams)**: group D needs `CL_flow_stock` (CL5I030/CL5I040 + SAP), `CL_flow_custcode` (CL4I010's per-contract loop with the error branch), and `CL_state_stock_status` if step 8 says yes. The CL3I010 broadcast is best drawn inside the activity diagram, not its own flow.
- **Step 11 (user doc verify pack)** — add: `COUNT(*)` on `CL_ALERT_MESSAGE` split by `STOP_DATE < sysdate` (the un-purged backlog since 2017-11-09) plus `MIN(START_DATE)`, `MAX(STOP_DATE)`, `MAX(LENGTH(MESSAGE))`, and whether a `PROGRAMID` column exists; `CL_STOCK_ITEM` row count per `STOCK_STATUS` **and** per `DELETE_FLAG` (guarding duplicate natural keys with a `MAX()` scalar subquery, never a bare `PROJ_ID+MODEL_CODE+HOUSE_NO` join); count of `CT_CONTRACT` rows with `CUST_CODE` null (CL4I010's working set); `CT_DUE_LOG` rows with `DUE_TYPE='E'` by year; and a check of `CT_STATUS_CODE` values actually present, to settle OQ-D13.
- **Step 10 (technical HTML)**: three titles for CL5I030 (§2), the copy-pasted menu label for `test_ออก_Microsoft_Word` (§7), and the bounded-depth caveat on testBapi (§0.1, §8) must all be carried through verbatim; do not silently normalise them. The risk section must group **three** unguarded SAP write paths reachable from the CL menu — CL1I050's `DELETE FROM CL_BANK` (step 4 §1.3), `test_ออก_Microsoft_Word` (§7), and testBapi's 15 posting pages (§8) — plus CL4I010's free-text SQL (§1.2).
- **`test*` screens rule**: CLAUDE.md flags `testLOV` / `test_ออก_Microsoft_Word` / `testBapi` as real production pages. Step 5 verified all three from source. Two of the three (`test_ออก_Microsoft_Word`, `testBapi`) write to SAP; only `testLOV` is inert. Any later step that summarises them must not collapse them into one "test screens" row.
