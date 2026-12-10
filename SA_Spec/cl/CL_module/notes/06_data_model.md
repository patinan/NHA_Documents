# CL Module SA — Step 6: Data model pass

Scope per `CL_module_SA_plan.md` step 6. Single full pass over the module's two data-access files plus the EJB deployment descriptors:

| Source | Lines | Role |
|---|---|---|
| `nhaWEB/src/nha/cl/action/query/utils/CLQueryUtils.java` | 4,372 | static JDBC, web tier, no EJB |
| `nhaEJB/ejbModule/nha/cl/session/CLCtrlBean.java` | 2,307 | CMT session bean: entity-bean writes + its own plain JDBC |
| `nhaEJB/ejbModule/META-INF/ejb-jar.xml` | 17,620 | `prim-key-class` / `primkey-field` per entity |
| `nhaEJB/ejbModule/META-INF/orion-ejb-jar.xml` | 5,375 | CMP entity → physical table binding (`table="..."`) |
| `nhaEJB/ejbModule/nha/cl/entity/*PK.java` | 71 files | composite PK field lists |

Schema authority: `../nha-backend/db/existing_schema.sql` (columns) and `existing_schema.sql.bak-2026-06-22` (PK / indexes; the current dump is constraint-stripped). Object existence and object *type* verified against the live DB with `nha-dbq.sh` on 2026-08-21 (`all_objects`, owner `NHAFE`).

Line numbers cite the **original TIS-620 files**; reading copies were produced with `iconv -f windows-874 -t utf-8 -c`, which preserves line numbering.

Screens whose inline SQL was already traced in steps 3–5 (CL1I020_1 `saveClCancelBean`, CL1I051 `saveMappingBankBean`, CL4I010, CL5I030, CL5I040) are **not re-traced** here; only their tables are pulled into the catalog, with a pointer to the owning note.

---

## 0. Corrections to facts asserted in earlier steps

These are load-bearing and must be applied to steps 7–11.

**C-1. "CL0I030 is the only real physical delete" — false, by a wide margin.**
Steps 2/3/5 progressively weakened this claim. The full census (§5) is **21 physical-delete sites in `CLCtrlBean` alone** — 21 distinct methods hitting 17 tables (14 of them CL's own, plus `FW_ORGANIZATION`, and two tables that do not exist). Every CL master table with a maintenance screen is physically deleted. There is no soft-delete convention in CL except `CL_STOCK_ITEM.DELETE_FLAG`, and that column is *not* used by the delete methods — it is used by SAP-sync and by CL5I040 (`notes/05`, §3).

**C-2. "`CLCtrlBean.java:2018` is the only `setRollbackOnly()` in CL" (plan, step-5 additions) — false.**
There are **16 live `setRollbackOnly()` sites** in `CLCtrlBean.java` plus one commented out:
`107`(deleteClBusinessPlace:116) · `354`(saveCLAmphur:384) · `555`(CL0I020Save:599) · `1338`(cl1I020SaveTbClModel:1361) · `1459`(cl1I020SaveTbSubClModel:1482) · `1505`(cl1I020SaveTbClProject:1569, 1583, 1587) · `1593`(cl1I020SaveTbClStockItem:1626, 1648, 1655) · `2006`(saveAlertMessage:2018, 2068, 2072, 2076) · `2090`(saveClModelRE1P060:2105) · commented at `saveStockStatusCT5I010:2149`.
What remains true, and is the sharper statement: **rollback discipline is present only inside the EJB session bean.** Every web-tier JDBC path (`CLQueryUtils`) either has no transaction at all or opens a manual one and never rolls it back (§6).

**C-3. `CL_STOCK_ITEM.STOCK_STATUS` code `3` carries two different meanings inside a single file.**
`queryStatusHouseListCl:3186` decodes `3` = `ซ่อมปรับปรุง`; `queryStatusHouseList:3311` decodes `3` = `ว่างไม่พร้อมขาย`. Code `1` likewise reads `จอง/เช่า` in one and `ไม่ว่าง` in the other. See §7.1 — this is the single most important input to step 8's status table.

**C-4. Three entity beans are wired to tables that do not exist in the database.**
`ClBankBr → CL_BANK_BR`, `ClEmp → CL_EMP`, `ClProjectItem → CL_PROJECT_ITEM`. All three are absent from both schema dumps *and* absent from `all_objects` for every owner on the live server (checked 2026-08-21). See §2.3 — this settles CL1I060 (สาขาธนาคาร) definitively.

**C-5. CL is the whole system's arbitrary-SQL gateway.**
`CLCtrlBean.forExecuteUpdate(String):1088` and `CLCtrlBean.selectString(String):1110` execute any string handed to them. `nha/common/ctrl/CtrlUtils.java:328,342` exposes them statically to every module; callers include CT, PM and CL screens (§3, path (f)). This is the same class of exposure as CL4I010's free-text SQL box (`notes/05` §1) but reachable from ten other screens.

---

## 1. Table catalog

Census method: every string literal in the two files was tokenised and every `CL_/CT_/PM_/PC_/RE_/DM_/FW_/V_/BAPI_` identifier collected, then hand-filtered against the schema to separate table names from column names. This catches old-style comma joins, which a `FROM <word>` regex misses (`queryAlertMessage2` alone names 20 objects).

### 1.1 CL-owned tables — written by CL screens

| Table | Cols | Thai description (schema comment) | Ops in CL | Key columns used | Owning screen(s) |
|---|---|---|---|---|---|
| `CL_PROJECT` | 41 | ข้อมูลโครงการ | R U D | `PROJ_ID` (PK), `PROJ_CODE`, `PROJ_STATUS`, `PROJ_TYPE`, `BP_CODE` | CL1I020, CL1I021, CL1I022 |
| `CL_MODEL` | 10 | ข้อมูลแบบบ้าน | R I U D | `PROJ_ID`+`MODEL_ID` (PK), `MODEL_CODE` | CL1I020_1, CL5I010 |
| `CL_SUB_MODEL` | 6 | ข้อมูลทำเล/ชั้น | R I U D | `PROJ_ID`+`SUB_MODEL_ID` (PK), `SUB_MODEL_CODE` | CL1I020_1_1, CL5I020 |
| `CL_STOCK_ITEM` | 14 | ข้อมูลรายละเอียดบ้านจาก SAP | R I U D | `CL_MATERIAL_NO` (PK), `PROJ_ID`, `MODEL_CODE`, `SUB_MODEL_CODE`, `HOUSE_NO`, `STOCK_STATUS`, `DELETE_FLAG` | CL5I030, CL5I040, CL1I020 |
| `CL_BUSINESS_PLACE` | 30 | ข้อมูลหน่วยงานการเคหะ | R I U D | `BP_CODE` (PK), `BA_CODE`, `BP_PROVINCE` | CL0I010-adjacent, CL1I090 |
| `CL_BUSINESS_AREA` | 8 | ข้อมูล BUSINESS UNIT | R I U D | `BA_CODE` (PK) | CL0I050 |
| `CL_LOCATION` | 21 | ข้อมูลจังหวัด/อำเภอ | R I U D | `LOC_CODE` (PK), `PROV_CODE`, `AMP_CODE`, `LOC_FULL_CODE` | CL0I020 |
| `CL_TITLE` | 6 | ข้อมูลคำนำหน้า | R I U D | `TITLE_CODE` (PK) | CL0I040 |
| `CL_HOLIDAY` | 5 | ข้อมูลวันหยุด | R I U D | `HOL_DATE` (PK), `HOL_TYPE` | CL1I070 |
| `CL_NHA` | 6 | ข้อมูล กคช. | R I U D | `NHA_CODE` (PK) | CL0I010 |
| `CL_BANK` | 7 | ข้อมูลธนาคาร | R **wipe+reload** | `BANK_CODE`+`BANK_BR_CODE` (PK), `DELETE_FLAG` | CL1I050 |
| `CL_ACCOUNT` | 6 | รหัสบัญชี | R I | `ACC_CODE` (PK) | CL1I051 |
| `CL_COUNTER_PAYMENT_CHANNEL` | 5 | กำหนดช่องรับชำระที่ counter | R I U D | `BP_CODE`+`COUNTER_CHANNEL` (PK), `MAC_ADDRESS` (unique idx) | CL2I010 |
| `CL_CANCEL_PROJ` | 9 | (no comment) — ใบขอยกเลิก/ปรับลดหน่วยโครงการ | R I U | `PROJ_CANCEL_ID`, `PROJ_ID`, `DOC_NO`, `CANCEL_STATUS` | CL1I022 |
| `CL_CANCEL_PROJ_H` | 10 | (no comment) — history of the above | R I | `PROJ_CANCEL_ID`+`CHG_SEQ` (**declared PK**) | CL1I022 |
| `CL_ALERT_MESSAGE` | 7 | ข้อมูลการแจ้งเตือน | R I U D | `SEQ` (PK), `START_DATE`, `STOP_DATE` | CL3I010 |
| `CL_STOCK_MODIFY_LOG` | 20 | ตารางปรับปรุง Stock | I only | `STOCK_LOG_PK`, `CHANGE_TYPE` | CL5I010/CL5I020 (audit) |
| `CL_LINKAGE_CONFIG` | 6 | (no comment) — MOI smart-card service config | R | `SERVICE_ID` | MOI linkage |
| `CL_LINKAGE_TRAN_LOG` | 8 | (no comment) | I only | `CARD_ID`, `PROGRAM_ID` | MOI linkage |
| `CL_LINKAGE_TRAN_LOGIN` | 5 | log ผู้ขอใช้งานกรมการปกครอง | I only | `ID_CARD` | MOI linkage |
| `CL_RUNNING` | 4 | ตารางเก็บข้อมูล running number | (via `genSequence`) | `TABLE_NAME`+`FIELD_NAME`+`VALUE` (**declared PK**) | all sequence generation |

### 1.2 CL-owned tables — read-only reference / lookup

`CL_PROVINCE` (3) ข้อมูลจังหวัด · `CL_AMPHUR` (3) ข้อมูลอำเภอ/เขต · `CL_STD_MODEL` (4) Standard แบบบ้านจาก PS · `CL_STD_SUB_MODEL` (4) ทำเล/ชั้นจาก PS · `CL_MODEL_70` (3) · `CL_DEPT_ORDER` (3) · `CL_PLAN_PROJECT` (4) · `CL_MESSAGE` (7) ข้อมูลข้อผิดพลาด · `CL_STOCK_ITEM_CHANGE` (17) และ `CL_STOCK_ITEM_DELETE` (15) — snapshot tables that CL only **re-keys** during the CL5I020 cascade, never inserts into.

`CL_MESSAGE` is the resolution table behind `NhaAction.handleException` error codes; its Thai text is not in the repo — dumping it stays a step-11 deliverable.

### 1.3 Non-CL tables reached from CL code

| Table | Direction | Where | Note |
|---|---|---|---|
| `CT_CONTRACT` | R + **W** | `queryCountIsActive:2360`, `cl1I020QueryCkDataTbCtContract:1412`, `processUpdateModelHouse:2535`, `processUpdateSubModelHouse:2893`; W of `CUST_CODE` from CL4I010 (`notes/05` §1) | biggest outbound edge |
| `CT_CONTRACT_H`, `CT_CONTRACT_DELETE`, `CT_CONTRACT_LP`, `CT_FIXED_CONTRACT`, `CT_ATTACH`, `CT_AT_LP_ITEM`, `CT_LEASE_ITEM`, `CT_LP_LEASE`, `CT_LP_LEASE_ITEM`, `CT_SUB_LEASE` | **W** | the two re-key cascades §3(c) | CL rewrites CT keys |
| `CT_STATUS`, `CT_CONTRACT_TYPE1`, `CT_AUTHORIZED`, `CT_CHANGE_MATURE_DATE`, `CT_DOC_TRANSFER`, `CT_TERM_OF_PAYMENT`, `CUST_STATUS` | R | `queryAlertMessage2:320`, `queryStatusHouseList:3299` | code-decode only |
| `PC_SET_LEASE`, `PC_SET_INSTALMENT`, `PC_CONDITION_PAYMENT`, `PC_CONDPAY_DET`, `PC_LEASE_PAY_ADD`, `PC_LP_LEASE`, `PC_LP_LEASE_ITEM`, `PC_LP_SET` | **W** | the two re-key cascades | CL rewrites PC pricing keys |
| `RE_CUST_BOOK`, `RE_BLOCK_LIST` | R + **W** | `cl1I020QueryCkDataTbReCustBook:1458` (R); cascade steps 2.1/2.2 (W) | booking rows re-keyed |
| `DM_TR_RFG`, `DM_TR_RFG1..3`, `DM_TR_TIME` | **W** | cascade steps 2.20–2.24 | turnaround stats re-keyed |
| `PM_MAPPING_BANK` | R + **W** | `queryBankAcc:3892`, `checkMappingBankId:4003`, `clMaxHouseBank:4051`, `clMaxMappingBank99:4093`, `clMaxMappingBankId:4132`, `InsertPmMappingBank:4255`, `UpdatePmMappingBank:4332` | CL1I051 owns PM's bank mapping |
| `CT_DUE_LOG` | **W** | not written from `CLQueryUtils`/`CLCtrlBean` at all — it is written on CL4I010's BAPI error path inside `CTcallBapiZar` (`notes/05` §1), and a second write is commented out at `CL5I030Action.java:243-250`. Present in **both** dumps (`existing_schema.sql:25048`, `.bak:11772`), 11 columns, `comment on table … is 'รายการตั้ง Due ที่เกิด Error'`, keyed `CONTRACT_ID + DUE_DATE + SEQ_NO` (all `not null`), with `PROGRAM_ID` and `BAPI_NAME` identifying the caller | the only place a failed CL4I010 posting is recorded in the database rather than in `D:/ct_offline_messages/` |
| `PM_PURPOSE_ACC_OPEN`, `PM_COST_CTR`, `PM_PROFIT_CTR` | R | `queryBankAcc:3910`, `queryClProject`/`queryAlertMessage2` | |
| `FW_USER`, `FW_ORGANIZATION` | R + **W** | `getFwUserbyPersonalId:3442`, `queryBpShortName:3742`, `queryOrganizaByCondition:2183`; W via `CLCtrlBean.saveFwOrganization:2263` | CL1I090 maintains an FW table |
| `INITIAL_PROGRAM_CONFIG` | R | `getClConfigByCondition:3388` | CL1I080 |
| `BAPI_ZAR_I_016_LOG` | **W** | `CLCtrlBean.saveTbBapiZarI016Log:2226`, called only from `bapiUtil/zar/CallBapiZar.java:1545,1636,1733` | CL bean logs another module's BAPI |

### 1.4 Views and sequences

Both schema dumps contain **zero** `CREATE VIEW` and **zero** `CREATE SEQUENCE` statements — they are table-only. Absence from the dump is therefore not evidence of absence. Verified against the live DB instead (2026-08-21):

| Object | Type (live) | Owner | Used at |
|---|---|---|---|
| `V_CL_PROJECT` | VIEW | NHAFE (+ 8 other schemas hold their own copy) | `queryAlertMessage2:362` |
| `V_CL_PROJ_TYPE` | VIEW | NHAFE | `queryAlertMessage2:363` |
| `V_CONTRACT_LEASE` | VIEW | NHAFE | `queryAlertMessage2:467` |
| `CL_MODEL_SEQ` | SEQUENCE | NHAFE | `CLCtrlBean.cl1I020SaveTbClModel:1378` |
| `CL_SUBMODEL_SEQ` | SEQUENCE | NHAFE | `CLCtrlBean.cl1I020SaveTbSubClModel:1441` |

View definitions are not in the repo either; resolved from `all_dependencies` (NHAFE):

| View | Base objects |
|---|---|
| `V_CL_PROJECT` (5,639 chars) | `CL_PROJECT`, `CL_BUSINESS_PLACE`, `CL_BUSINESS_AREA`, `CL_OLD_NEW_PROJECT`, `PM_PROFIT_CTR`, `PM_PROFIT_NODE` |
| `V_CL_PROJ_TYPE` (1,552) | `CL_PROJECT`, `CL_PROJ_TYPE`, `CL_SUB_PROJ_TYPE`, `CL_PLAN_PROJECT` |
| `V_CONTRACT_LEASE` (1,820) | `CT_CONTRACT`, `CT_STATUS`, `CUST_STATUS`, `DM_STATUS`, `CL_TITLE` |

This adds five objects the string census could not see, because CL only ever names the view: `CL_PROJ_TYPE`, `CL_SUB_PROJ_TYPE`, `CL_OLD_NEW_PROJECT`, `PM_PROFIT_NODE`, `DM_STATUS`. Note `V_CL_PROJECT` reaches into PM — every CL screen that filters projects is transitively dependent on PM's profit-centre hierarchy.

`CL_MODEL_ID` / `CL_SUB_MODEL_ID` therefore come from Oracle sequences, **not** from `CL_RUNNING` — so `CL_RUNNING`/`genSequence` and the sequences are two independent numbering mechanisms living side by side (OQ-E5).

### 1.5 Tables that do not exist

| Entity bean | `table=` in `orion-ejb-jar.xml` | In dumps | In live `all_objects` (any owner) |
|---|---|---|---|
| `ClBankBr` | `CL_BANK_BR` | no | **no** |
| `ClEmp` | `CL_EMP` | no | **no** |
| `ClProjectItem` | `CL_PROJECT_ITEM` | no | **no** |

`CLQueryUtils.queryClBankBr:2008` selects `FROM CL_BANK_BR` and would raise ORA-00942 on every call. The nearest live objects are `CL_BANK`, `CL_BANK_BAK`, `CL_BANK_TRANSFER`.

**This resolves CL1I060 (สาขาธนาคาร).** Bank branches are not a separate table: `CL_BANK`'s PK is the composite `(BANK_CODE, BANK_BR_CODE)` and it carries `BANK_BR_NAME`, i.e. branch is a column set inside `CL_BANK`. `CL_BANK_BR` is a design that was abandoned before deployment. Combined with the menu comment-out (step 1) and `saveClBankBr:978` being unreachable, CL1I060 is not "a screen we should migrate later" — it is a screen that could never have run. Same conclusion for `ClEmp`/`ClProjectItem`: dead code, safe to drop from the migration scope.

---

## 2. Entity beans: bean → table → primary key

Source: `orion-ejb-jar.xml` (`<entity-deployment name= ... table= ...>`) for the physical binding, `ejb-jar.xml` (`<prim-key-class>` / `<primkey-field>`) for the key, and `nha/cl/entity/*PK.java` for composite key fields. All 20 CL entities use `data-source="jdbc/nhaXADS"` with `exclusive-write-access="true"` and `update-changed-fields-only="true"`.

### 2.1 Single-field keys

| Bean | Table | `prim-key-class` | `primkey-field` |
|---|---|---|---|
| `ClProject` | `CL_PROJECT` | `java.lang.String` | `projId` |
| `ClStockItem` | `CL_STOCK_ITEM` | `java.lang.String` | `clMaterialNo` |
| `ClNha` | `CL_NHA` | `java.lang.String` | `nhaCode` |
| `ClProvince` | `CL_PROVINCE` | `java.lang.String` | `provCode` |
| `ClTitle` | `CL_TITLE` | `java.lang.String` | `titleCode` |
| `ClBusinessArea` | `CL_BUSINESS_AREA` | `java.lang.String` | `baCode` |
| `ClBusinessPlace` | `CL_BUSINESS_PLACE` | `java.lang.String` | `bpCode` |
| `ClLocation` | `CL_LOCATION` | `java.lang.String` | `locCode` |
| `ClHoliday` | `CL_HOLIDAY` | `java.lang.String` | `holDate` |
| `ClAccount` | `CL_ACCOUNT` | `java.lang.String` | `accCode` |
| `ClAlertMessage` | `CL_ALERT_MESSAGE` | `java.lang.Integer` | `seq` |
| `ClEmp` | `CL_EMP` *(table absent)* | `java.lang.Integer` | `userCode` |

### 2.2 Composite keys

| Bean | Table | PK class | Fields, in declaration order |
|---|---|---|---|
| `ClModel` | `CL_MODEL` | `ClModelPK` | `projId`, **`modelId`** |
| `ClSubModel` | `CL_SUB_MODEL` | `ClSubModelPK` | `projId`, **`subModelId`** |
| `ClAmphur` | `CL_AMPHUR` | `ClAmphurPK` | `ampCode`, `provCode` |
| `ClBank` | `CL_BANK` | `ClBankPK` | `bankCode`, `bankBrCode` |
| `ClCounterPaymentChannel` | `CL_COUNTER_PAYMENT_CHANNEL` | `ClCounterPaymentChannelPK` | `bpCode`, `counterChannel` (BigDecimal) |
| `ClRunning` | `CL_RUNNING` | `ClRunningPK` | `fieldName`, `tableName`, `value` |
| `ClBankBr` | `CL_BANK_BR` *(table absent)* | `ClBankBrPK` | `bankBrCode`, `bankCode` |
| `ClProjectItem` | `CL_PROJECT_ITEM` *(table absent)* | `ClProjectItemPK` | `modelCode`, `projId`, `subModelCode` |

### 2.3 What the database actually declares

The current dump is constraint-stripped; the `.bak-2026-06-22` dump is not. In it the constraints are written **column-level and on a continuation line** (`CL_MATERIAL_NO VARCHAR2(18) not null\n    primary key,`), which a single-line regex misses — worth stating because it is easy to conclude "CL has no constraints", and that is wrong.

| Table | Declared PK | Declared FK | Unique | Bean key agrees? |
|---|---|---|---|---|
| `CL_PROJECT` | `PROJ_ID` | — | `PROJ_CODE` unique | yes |
| `CL_MODEL` | `PROJ_ID, MODEL_ID` | `PROJ_ID → CL_PROJECT` | — | yes (`ClModelPK`) |
| `CL_SUB_MODEL` | `PROJ_ID, SUB_MODEL_ID` | `PROJ_ID → CL_PROJECT` | — | yes (`ClSubModelPK`) |
| `CL_STOCK_ITEM` | `CL_MATERIAL_NO` | `PROJ_ID → CL_PROJECT` | — | yes |
| `CL_BANK` | `BANK_CODE, BANK_BR_CODE` | — | — | yes (`ClBankPK`) |
| `CL_COUNTER_PAYMENT_CHANNEL` | `BP_CODE, COUNTER_CHANNEL` | — | — | yes |
| `CL_RUNNING` | `TABLE_NAME, FIELD_NAME, VALUE` | — | — | yes |
| `CL_CANCEL_PROJ` / `CL_CANCEL_PROJ_H` | `PROJ_CANCEL_ID` / `PROJ_CANCEL_ID, CHG_SEQ` | — | — | n/a (no entity) |
| `CL_ALERT_MESSAGE` | `SEQ` | — | — | yes |
| `CL_BUSINESS_AREA`, `CL_TITLE`, `CL_HOLIDAY`, `CL_ACCOUNT`, `CL_NHA`, `CL_STD_MODEL`, `CL_STD_SUB_MODEL`, `CL_MESSAGE`, `CL_MODEL_70`, `CL_LINKAGE_CONFIG`, `INITIAL_PROGRAM_CONFIG` | single column | — | — | yes where an entity exists |
| **`CL_BUSINESS_PLACE`** | **none** | — | — | bean keys `bpCode` — **not enforced** |
| **`CL_LOCATION`** | **none** | — | `LOC_FULL_CODE, LOC_CODE` index (non-unique) | bean keys `locCode` — **not enforced** |
| **`CL_AMPHUR`, `CL_PROVINCE`** | **none** | — | — | `ClAmphurPK` — **not enforced** |
| **`CL_STOCK_ITEM_CHANGE`, `CL_STOCK_ITEM_DELETE`, `CL_STOCK_MODIFY_LOG`, `CL_DEPT_ORDER`, `CL_PLAN_PROJECT`, `CL_LINKAGE_TRAN_LOG`, `CL_LINKAGE_TRAN_LOGIN`, `BAPI_ZAR_I_016_LOG`** | **none** | — | `STOCK_LOG_PK` unique on `CL_STOCK_MODIFY_LOG` | log/snapshot tables |

So the entity beans and the database agree everywhere a PK exists. The gaps are the four master tables with **no** declared key — `CL_BUSINESS_PLACE`, `CL_LOCATION`, `CL_AMPHUR`, `CL_PROVINCE` — where uniqueness is enforced only by the CMP layer, i.e. only when a row is written through the EJB (path (a)) and not when it is written through `CLQueryUtils` or an external tool.

The three FKs (`CL_MODEL`, `CL_SUB_MODEL`, `CL_STOCK_ITEM` → `CL_PROJECT`) explain the deletion order in `cl1I020DeleteTbClProject:1694` — children first, parent last (§5 #17); it is not defensive style, it is the only order the database will accept.

Supporting indexes (`.bak-2026-06-22`, CL tables only, 32 total):

- `CL_MODEL`: `UNIQUE IN1CL_MODEL (PROJ_ID, MODEL_CODE)` — a **second** unique identity alongside the PK `(PROJ_ID, MODEL_ID)`. Both are enforced, so a project cannot reuse a `MODEL_CODE` either. `CL_SUB_MODEL` mirrors this: `UNIQUE IN1CL_SUB_MODEL (PROJ_ID, SUB_MODEL_CODE)` plus non-unique `IN2CL_SUB_MODEL (SUB_MODEL_ID)`. This is why `MODEL_CODE`/`SUB_MODEL_CODE` can safely be the join key from `CL_STOCK_ITEM` — OQ-E6 is a naming decision, not a correctness risk.
- `CL_STOCK_ITEM`: `IN1 (PROJ_ID, MODEL_CODE)`, `IN2 (PROJ_ID, SUB_MODEL_CODE)`, `IN3 (PROJ_ID, HOUSE_NO)` — all **non-unique**. The PK is on `CL_MATERIAL_NO` only, so the natural key `(PROJ_ID, MODEL_CODE, HOUSE_NO)` is genuinely non-unique. That is the mechanism behind the `DELETE_FLAG='Y'` twins: a house that is deleted from MM and re-created gets a new material number while keeping the same natural key. Any join on the natural key must use a `MAX()` scalar subquery.
- `CL_PROJECT`: `IN1 (BP_CODE)`, `IN2 (INTERFACE_STATUS)`, `INX_CL_PROJECT_5 (PROJ_STATUS)`, `INX_CL_PROJECT_6 (PROJ_TYPE)`, `INX_CL_PROJ_TYPE (PROJ_TYPE, SUB_PROJ_TYPE, PLAN_PROJ_TYPE, INCOME_TYPE)`.
- `CL_COUNTER_PAYMENT_CHANNEL`: `AK1CL_COUNTER_PAYMENT_CHANNEL (MAC_ADDRESS)` — non-unique, which is why `CL2I010QueryCheckMacAddress:1227` exists as an application-level duplicate check.
- `CL_BUSINESS_PLACE`: `INX_CL_BUS (BP_CODE, ZONE)`, `ID_BP (BP_NAME)` — both non-unique; with no PK, nothing stops a duplicate `BP_CODE` written outside the EJB.

One schema-comment conflict worth carrying: the **bak** dump says `CL_STOCK_ITEM.MODEL_CODE` is `ID แบบบ้าน/อาคาร [= model_id ใน CL_MODEL]`, while the **current** dump corrects it to `[= model_code ใน CL_MODEL]` with a data check dated 2026-08-15 (`code=code` matches 604,808 of 613,964 rows; `code=id` matches only 170,064). Trust the current dump.

### 2.4 Answer to the step-3 §5 question: `saveClModel`'s commented-out WHERE

`CLCtrlBean.saveClModel:799-841` and `findByPrimaryClModel:780-797` are **completely gutted** — every branch body is commented out:

```java
public ClModelBean findByPrimaryClModel(String modelCode) ... {
    ClModelBean bean = new ClModelBean();
    ClModelLocal obj = null;
//      obj = home.findByPrimaryKey(modelCode);      // :787
    return bean;                                     // always the empty bean
}
```

```java
if(bean.getSaveFlag().equals("I")){
//         // obj = home.create(bean.getModelCode(),null);   // :806
} else if(bean.getSaveFlag().equals("U")){
//          obj = home.findByPrimaryKey(bean.getModelCode()); // :813
} else if(bean.getSaveFlag().equals("D")){
//          //obj = home.findByPrimaryKey(bean.getModelCode());
    obj.remove();                                    // :829  obj is still null
}
obj.setModelName(bean.getModelName());               // :834  obj is still null
```

Answers, in order:

1. **Would the commented WHERE have keyed on `MODEL_CODE` alone across all projects?** No — worse than that. It passes a *single* `String` to `findByPrimaryKey`, whose key class is the *composite* `ClModelPK(projId, modelId)`. And the value passed is `getModelCode()`, which is not even the `modelId` field the PK uses. So the commented-out code was doubly wrong: wrong arity **and** wrong field. That is almost certainly why it was commented out rather than fixed.
2. **What runs today?** `obj` is never assigned on any branch, so `obj.remove()` (`:829`) and `obj.setModelName(...)` (`:834`) both throw `NullPointerException`. `saveClModel` cannot succeed on any saveFlag value. Live callers: `CL1I030Action.java:67` and `CL1I030_1Action.java:143` — both on CL1I030 (แบบบ้าน/อาคาร), which is also commented out of the menu. Consistent.
3. **`findByPrimaryClModel` silently returns an empty bean** to `CL1I030_1Action.java:75, 216` and `PrepareCL1I030_1Action.java:46`, so the edit form would open blank rather than error.
4. The sibling pair for sub-models is disabled one level further out: `CL1I040Action.java:68` and `CL1I040_1Action.java:143` read `ClSubModelBean saveSuccess = null;//cLLocal.saveCLSubModel(bean);` — the *call site* is commented out, so CL1I040 (ทำเล/ชั้น) silently does nothing instead of throwing.

**Conclusion for the migration scope:** CL1I030 and CL1I040 are not merely menu-commented; their persistence layer was dismantled. Real model/sub-model maintenance happens only through CL1I020_1 / CL1I020_1_1 (`cl1I020SaveTbClModel:1338`, `cl1I020SaveTbSubClModel:1459`), which use `home.create(modelCode, projId, seqModelId)` with a sequence-generated `modelId` — the three-arg create that the gutted code never used.

---

## 3. The write paths — there are seven, not five

The plan lists five. Two more surface in this pass.

| # | Path | Where | Transaction |
|---|---|---|---|
| (a) | EJB CMP entity beans via `CLCtrlLocal.save*` / `delete*` | `CLCtrlBean`, 20 entities | container CMT; 16 `setRollbackOnly()` sites |
| (b) | EJB session method doing plain JDBC | 14 methods in `CLCtrlBean` (list below) | CMT declared, but JDBC on a **separate** pooled connection — not enrolled in the bean's transaction unless the DS is XA |
| (c) | static JDBC straight from the web tier, no EJB | most of `CLQueryUtils` | none |
| (d) | `new CLCtrlBean()` as a POJO in the web tier | `CL1I020_1Action.java:192` | none — container bypassed entirely |
| (e) | web-tier JDBC in a real JTA `UserTransaction` with `rollback()` | `CLQueryUtils.saveMappingBankBean:4174-4253` (CL1I051), `CL3I010Action.java:60-96` | correct |
| (f) | **arbitrary caller-supplied SQL executed by the CL session bean** | `CLCtrlBean.forExecuteUpdate:1088`, `selectString:1110` | CMT, but see below |
| (g) | **manual `setAutoCommit(false)` in the web tier with no rollback** | `CLQueryUtils.processUpdateModelHouse:2391`, `processUpdateSubModelHouse:2819` | broken (§6) |

### 3.1 Path (b) — session-bean methods that bypass their own entity beans

`cl1I050SaveClBank:908` · `forExecuteUpdate:1088` · `selectString:1110` · `queryErrorMsg:1141` · `querySapClProject:1171` · `queryModel70:1244` · `queryUpdateLOCATION:1282` · `cl1I020SaveTbSubClModelAll:1424` · `deleteClStockItem:1787` · `CL2I010DeleteTable:1858` · `updateProjStatusClProject:2168` · `updateSaleAgencyClProject:2188` · `updatePostAgencyClProject:2207` · `saveTbBapiZarI016Log:2226`.

Two of them are hybrids that mix raw JDBC *and* entity-bean removal in one method (`deleteClStockItem`, `CL2I010DeleteTable`) — the JDBC part is an existence pre-check, the removal is CMP.

### 3.2 Path (f) — CL is the system's SQL gateway

```java
public void forExecuteUpdate(String statementS) throws Exception{      // CLCtrlBean:1088
    conn = getDSConnection();
    stmt = conn.createStatement();
    if(statementS != null){ int update = stmt.executeUpdate(statementS); }
    ...
}
public String selectString(String sql) throws Exception{               // CLCtrlBean:1110
    rs = stmt.executeQuery(sql);
    if(rs.next()){ str = rs.getString("STR"); }      // caller must alias its column "STR"
}
```

`nha/common/ctrl/CtrlUtils.java:328,342` publishes both as static helpers that look up `java:comp/env/ejb/CLCtrl` and delegate. Live callers outside CL: `CT3I090_6Action.java:345,347` (block / un-block), `CT7I010_1Action.java:208`, `PM2I010Action.java:231,926,946`, `PM2I011Action.java:267,1262`, `PM2I070Action.java:177`, `PM2I070ActionOld.java:212`, `CT3I052_1Action.java:430,1848,2555`, `CT3I050_1Action.java:389`. Inside CL: `CL0I020_1Action.java:105`, `CL4I010Action.java:96,106,117,134,145`, `PrepareTestBookMarkAction.java:60,63`.

Consequence for the SA: **any statement executed through this pair is invisible to a per-screen table analysis** — the SQL text lives in the calling Action, not in a query-utils class. The `notes/05` finding about CL4I010 is one instance of a system-wide pattern; every one of the CT/PM call sites above builds its statement by string concatenation too.

`CLCtrlBean.getCL():1137` is a dead stub — `return null;`.

### 3.3 Sequence generation is DDL at runtime

`genSequence(String)` is inherited from `nha/ct/session/AbstractDCSSessionBean.java:184-223` (CL's session bean extends it, `CLCtrlBean.java:26`). It:

1. counts `user_sequences` for the given name, with the name **concatenated** into the SQL (`:193`);
2. if absent, issues `CREATE SEQUENCE <name> START WITH 1 INCREMENT BY 1 NOMAXVALUE MINVALUE 1 NOCACHE NOCYCLE ORDER` (`:198-206`) — again by concatenation;
3. then selects `<name>.nextVal` (`:208`).

Two consequences worth recording. **DDL in Oracle commits implicitly**, so the first call that has to create a sequence commits everything the enclosing CMT transaction had done up to that point — the rollback guarantees of path (a) do not hold across a `genSequence` call. And the sequence name reaches both statements unescaped.

CL calls it with the literals `"CL_MODEL_SEQ"` (`CLCtrlBean:1378, 1389`) and `"CL_SUBMODEL_SEQ"` (`:1441`), plus `CtrlUtils.genSequence` from the web tier (commented out at `CtrlUtils.java:319`).

### 3.4 The cross-module re-key cascades (paths (c)+(g))

`CLQueryUtils.processUpdateModelHouse:2391-2724` — CL5I010 แก้ไขแบบบ้าน. 25 numbered UPDATE steps in one `setAutoCommit(false)` block, every statement built by string concatenation, touching:

`RE_CUST_BOOK` (2.1) · `RE_BLOCK_LIST` (2.2) · `PC_LP_LEASE` (2.3) · `PC_LP_LEASE_ITEM` (2.4) · `PC_LEASE_PAY_ADD` (2.5) · `PC_LP_SET` (2.6) · `PC_SET_INSTALMENT` (2.7, 2.9) · `PC_CONDITION_PAYMENT` (2.8) · `PC_SET_LEASE` (2.10) · `CT_ATTACH` (2.11) · `CT_AT_LP_ITEM` (2.12) · `CT_CONTRACT` (2.13) · `CT_CONTRACT_H` (2.14) · `CT_FIXED_CONTRACT` (2.15) · `CT_LEASE_ITEM` (2.16) · `CT_LP_LEASE` (2.17) · `CT_LP_LEASE_ITEM` (2.18) · `CT_SUB_LEASE` (2.19) · `DM_TR_RFG` (2.20) · `DM_TR_RFG1` (2.21) · `DM_TR_RFG2` (2.22) · `DM_TR_RFG3` (2.23) · `DM_TR_TIME` (2.24) · `CL_STOCK_ITEM` (2.25, sets `DELETE_FLAG='Y'` on the old material number).

`CLQueryUtils.processUpdateSubModelHouse:2819-3138` — CL5I020 แก้ไขทำเล ชั้น. 23 numbered steps, same shape:

`CL_STOCK_ITEM` (2.1) · `CL_STOCK_ITEM_CHANGE` (2.2) · `CL_STOCK_ITEM_DELETE` (2.3) · `CT_ATTACH` (2.5) · `CT_AT_LP_ITEM` (2.6) · `CT_CONTRACT` (2.7) · `CT_CONTRACT_DELETE` (2.8) · `CT_CONTRACT_H` (2.9) · `CT_LEASE_ITEM` (2.10) · `CT_LP_LEASE_ITEM` (2.11) · `CT_SUB_LEASE` (2.12) · `DM_TR_RFG`/`1`/`2`/`3` (2.13–2.16) · `PC_LEASE_PAY_ADD` (2.17) · `PC_CONDITION_PAYMENT` (2.18) · `PC_LP_LEASE_ITEM` (2.19) · `PC_LP_SET` (2.20) · `PC_SET_LEASE` (2.21 **and** 2.22) · `PC_CONDPAY_DET` (2.23).

Three defects visible in the sub-model cascade:

- **Step 2.4 does not exist** — the numbering jumps 2.3 (`:2851`) → 2.5 (`:2863`). Something was removed without renumbering, and nothing in the file records what.
- **Steps 2.21 and 2.22 both update `PC_SET_LEASE`** (`:3068`, `:3081`). 2.21's own comment reads `กำหนดราคาจะซื้อจะขาย-เช่าซื้อ`, which is `PC_SET_INSTALMENT` — a copy-paste that leaves `PC_SET_INSTALMENT` un-rekeyed by this routine while `PC_SET_LEASE` is written twice.
- **Step 2.23 writes the sub-model id into `MODEL_ID`**: `update PC_CONDPAY_DET set model_id = '<newSubModelId>' where ... and sub_model_id = ...` (`:3094`). Every other step in the routine sets `sub_model_id`. If this ever fires it corrupts the model key of a pricing-detail row.

These three are new (not in `notes/03`) and belong in the step-8 impact list.

---

## 4. `saveFlag` — what it actually is

There are **two independent flags**, and they are not the same field.

### 4.1 `saveFlag` — server-side, on the bean handed to `CLCtrlBean`

Values, from `nha/common/utils/NhaConstants.java`: `STRING_EJB_I = "I"` (`:82`), `STRING_EJB_U = "U"` (`:81`), `STRING_D = "D"` (`:59`), `BLANK_VALUE = ""` (`:1006`).

Distribution in `CLCtrlBean.java`: 19 × `"I"`, 12 × `"U"`, 11 × `"D"`, 1 × `"E"`.

- `"I"` → `home.create(...)`.
- `"U"` → `home.findByPrimaryKey(...)` then setters (CMP flushes on transaction commit).
- `"D"` → **`obj.remove()` — a physical row delete in every case**. No CL `save*` method translates `"D"` into a flag update. See §5.
- `""` / null → `saveClBusinessPlace:53` treats blank as insert; `saveAlertMessage:2081` throws `ไม่พบ saveFlag กรุณาตรวจสอบ` on null.
- `"E"` → appears exactly once, `cl1I020SaveTbClProject:1537`. It is **update-with-optimistic-lock**: the `lastDate` carried on the bean is compared and a `RowWasUpdatedException` is raised on mismatch. `"U"` has no such check.

### 4.2 `flagSaveTable` — client-side grid state machine (CL1I020_1_1)

`CL1I020_1_1Action.java:66-93` maintains a *separate* per-row field, `flagSaveTable`, on the in-session `Table` object, with four states and a translation to `saveFlag`:

| Row state | Meaning (verbatim comment) | Becomes |
|---|---|---|
| `I` | `เป็นค่าจากการสร้าง rec ใหม่` | `I` + new `CL_MODEL_SEQ` value |
| `D` | `เป็นค่าจากการสร้าง rec ใหม่ แต่มีการแก้ไข้ข้อมูล อีกหลายครั้ง` | `I`, keeps the existing `modelId`, old row removed from the grid |
| `E` | `มีการแก้ไข้ rec ที่มีการ query` | `E` (locked update), carries `lastDate` |
| `Q` | `เป็นค่าที่ทได้มาจากการ query ยังไม่ได้มรการแก้ไข้ข้อมูล` | `E` |
| (bean absent) | `ค่าที่ได่มาจากการสร้าง recound ใหม่` | `I` + new sequence value |

So client-side `D` does **not** mean delete — it means "a new row that has been re-edited". A reader who assumes one flag vocabulary will misread this screen. Deletion in CL1I020_1 goes through `cl1I020DeleteTbClModel` / `cl1I020DeleteTbClSubModel` instead, never through the flag.

### 4.3 Two unrelated key-generation mechanisms coexist

| Mechanism | Implementation | Used for |
|---|---|---|
| `CL_RUNNING` table via `getNextRunningNo(table, field, type)` | rows keyed `TABLE_NAME + FIELD_NAME + VALUE` | `CL_ALERT_MESSAGE.SEQ` (`saveAlertMessage:2029-2031`), `CL_CANCEL_PROJ` ids |
| Oracle sequences via `genSequence(name)` | creates the sequence by DDL on first use (§3.3) | `CL_MODEL.MODEL_ID` (`CL_MODEL_SEQ`), `CL_SUB_MODEL.SUB_MODEL_ID` (`CL_SUBMODEL_SEQ`) |

Neither is a superset of the other, and `CL1I020_1_1Action.java:70` calls `genSequence` from the **web tier** through a POJO-instantiated `clCtrlBean` (write path (d)) — so a grid row that is added and then abandoned still burns a sequence number.

---

## 5. Physical-delete census

Two idioms delete rows: `home.remove(pk)` on the local home, and `obj.remove()` on an already-found local. Both are physical `DELETE FROM`. Plus one literal SQL delete.

| # | Method | Table | Idiom | Line | Reached from |
|---|---|---|---|---|---|
| 1 | `deleteClBusinessPlace:107` | `CL_BUSINESS_PLACE` | `home.remove(bpCode)` | 113 | CL1I090-adjacent |
| 2 | `saveCLNha:144` (flag `D`) | `CL_NHA` | `obj.remove()` | 175 | CL0I010 |
| 3 | `saveCLProvince:210` (flag `D`) | `CL_PROVINCE` | `obj.remove()` | 240 | CL0I020 |
| 4 | `saveCLAmphur:279` (flag `D`) | `CL_AMPHUR` | `obj.remove()` | 310 | CL0I030 |
| 5 | `deleteClProject:329` | `CL_PROJECT` | `home.remove(projId)` | 334 | CL1I020 |
| 6 | `deleteCLAmphur:342` | `CL_AMPHUR` | `home.remove(ClAmphurPK)` | 347 | CL0I030 |
| 7 | `saveCLTitle:415` (flag `D`) | `CL_TITLE` | `obj.remove()` | 446 | CL0I040 |
| 8 | `saveCLEmp:485` (flag `D`) | `CL_EMP` *(table absent)* | `obj.remove()` | 515 | — |
| 9 | `saveClBusinessArea:643` (flag `D`) | `CL_BUSINESS_AREA` | `obj.remove()` | 673 | CL0I050 |
| 10 | `saveClModel:799` (flag `D`) | `CL_MODEL` | `obj.remove()` — **NPE, obj never assigned** | 829 | CL1I030 (dead) |
| 11 | `saveCLSubModel:862` (flag `D`) | `CL_SUB_MODEL` | `obj.remove()` | 892 | CL1I040 — call site commented out |
| 12 | `cl1I050SaveClBank:908` | `CL_BANK` | **`DELETE FROM Cl_BANK`** (whole table) | 917 | CL1I050 |
| 13 | `saveClBankBr:978` (flag `D`) | `CL_BANK_BR` *(table absent)* | `obj.remove()` | 1008 | CL1I060 (dead) |
| 14 | `saveClHoliday:1041` (flag `D`) | `CL_HOLIDAY` | `obj.remove()` | 1071 | CL1I070 |
| 15 | `cl1I020DeleteTbClModel:1661` | `CL_MODEL` | `home.remove(ClModelPK)` | 1665 | CL1I020_1 |
| 16 | `cl1I020DeleteTbClSubModel:1674` | `CL_SUB_MODEL` | `home.remove(ClSubModelPK)` | 1678 | CL1I020_1_1 |
| 17 | `cl1I020DeleteTbClProject:1694` | `CL_MODEL` + `CL_SUB_MODEL` + `CL_STOCK_ITEM` + `CL_PROJECT`, in that order | `obj.remove()` ×3 then `homeProj.remove()` | 1708, 1716, 1725, 1728 | CL1I020 |
| 18 | `deleteClStockItem:1787` | `CL_STOCK_ITEM` | `home.remove(clMaterialNo)` | 1827 | **PC** — `PC5I030Action:66`, `PC5I050Action:63`, `PC5I060Action:63` |
| 19 | `CL2I010DeleteTable:1858` | `CL_COUNTER_PAYMENT_CHANNEL` | `home.remove(PK)` | 1898 | CL2I010 |
| 20 | `saveAlertMessage:2006` (flag `D`) | `CL_ALERT_MESSAGE` | `local.remove()` | 2049 | CL3I010 |
| 21 | `saveFwOrganization:2263` (flag `D`) | `FW_ORGANIZATION` | `obj.remove()` | 2291 | CL1I090 — CL deletes an **FW** row |

Notes that matter downstream:

- **#12 is a full-table wipe.** `cl1I050SaveClBank` issues `DELETE FROM Cl_BANK` and then re-inserts from the SAP payload it was handed. If the SAP list arrives short or empty, `CL_BANK` is left short or empty, and every screen that resolves a bank code breaks at once. There is no `WHERE`, no count check and no backup step in the method. (`CL_BANK_BAK` exists on the live server — OQ-E2 asks whether it is this method's manual undo.)
- **#17 cascades across four tables with no referential check.** `cl1I020QueryCkDataTbCtContract:1412` and `cl1I020QueryCkDataTbReCustBook:1458` exist as pre-checks, but they live in `CLQueryUtils` (web tier) and are not called from inside the delete — the guard is on the screen, not on the data.
- **#18 has a fan-out bug.** The method loops over the passed arrays running `select * from CL_STOCK_ITEM where CL_MATERIAL_NO = '<projCode||modelCode||stockNo>'` and `break`s on the **first** hit (`:1806-1810`), then, if that one hit occurred, physically removes **every** material number in the array (`:1818-1829`). One existing row authorises the deletion of all of them. It also `return true` whether or not anything was deleted, and swallows every exception into `return false` with no `setRollbackOnly()` (`:1836-1838`).
- **#21 is CL writing another module's master table.** `FW_ORGANIZATION` is framework-owned; CL1I090 creates, updates and deletes rows in it (`CL1I090Action.java:64`, `CL1I090_1Action.java:60`).
- Only #1 sets `setRollbackOnly()` on failure. #5 and #6 catch `Exception` and only `log.error("", ex)` — a delete that fails is invisible to the user and to the transaction.

---

## 6. Transaction and rollback discipline

### 6.1 Inside the session bean (path (a)/(b))

16 live `setRollbackOnly()` sites, listed in §0 C-2. But CMT semantics defeat several of them: a **checked application exception does not roll back**; only `setRollbackOnly()` (or an unchecked/system exception) does.

The clearest case is `cl1I050SaveClBank:908-957`, the CL1I050 bank sync:

```java
conn = getXAConnection();                        // :915  XA — the DELETE is in the tx
String sql = "DELETE FROM Cl_BANK";              // :917  no WHERE
st.executeUpdate(sql);                           // :918
...
closeConnection(st, conn);                       // :925  connection released here
for (each SAP row) {
    try{ obj = home.create(bankCode, branchCode); ... }
    catch(CreateException ex){ messageStr += "มีข้อมูลซ้ำ BankCode = " + ...; }   // :941-943
}
if(messageStr.length() > 0){ throw new Exception(messageStr); }                    // :945-947
```

`throw new Exception(...)` is a checked application exception and there is **no `setRollbackOnly()` anywhere in the method**. So on a duplicate-bank-code payload the transaction still commits: `CL_BANK` has been emptied, the non-duplicate rows are in, the duplicates are gone, and the user sees an error message suggesting nothing was saved. Whether the caller compensates is a step-7 question for CL1I050's Action (`notes/04`).

### 6.2 Outside the container (paths (c)/(g))

`CLQueryUtils` opens its own pooled connections and, apart from `saveMappingBankBean:4174` (which uses a real `UserTransaction` and calls `rollback()` — `notes/04`), runs with autocommit. Each statement is its own transaction.

The two re-key cascades are worse than autocommit, because they *look* transactional:

```java
conn = AbstractNhaQueryUtils.getDSConnection();
conn.setAutoCommit(false);                 // processUpdateModelHouse:2400, processUpdateSubModelHouse:2828
...  25 (resp. 23) UPDATE steps, each in its own try/catch that rethrows ...
conn.commit();                             // :2690, :3104
} catch(Exception ex){
    throw ex;                              // :3106-3107  — no rollback()
} finally{
    closeResources(rs, ptmX, conn);        // × 26 (resp. × 24), same conn each time
}
```

There is **no `rollback()` call in either method**. A failure at step 2.17 rethrows past the `commit()` straight into the `finally`, which closes a connection still holding 16 uncommitted UPDATEs; what happens to them then is a property of the connection pool's return policy, not of this code. Either way the cascade is not atomic in any way the code guarantees, and half of a house-model change can land across RE/PC/CT/DM.

`closeResources(rs, ptm, conn)` is also called once per prepared statement with the **same** connection object, so the connection is closed 26 times.

### 6.3 The connection leak in CL5I040

Recorded in `notes/05` §3 and repeated here because it belongs to the data-access layer: `updateFlagDeleteClStockItem:3358-3383` opens `getDSConnection()` **inside** the per-row loop (`:3372`) and its `finally` calls `closeResources(rs, ptm, null)` (`:3381`) — the connection argument is `null`, so no connection is ever returned to the pool. Ticking N rows leaks N connections.

---

## 7. Hardcoded status and type values

### 7.1 `CL_STOCK_ITEM.STOCK_STATUS` — the module's only real status column, and it is decoded three different ways

| Site | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `queryStockStatusList:3147` (the dropdown that CL5I030 offers) | `ว่าง` | `จอง/เช่า` | `ตัดสต๊อค` | **excluded** — `where sti.stock_status IS Not NULL and sti.stock_status <> '3'` (`:3152`) |
| `queryStatusHouseListCl:3186` (CL5I030 result grid) | `ว่าง` | `จอง/เช่า` | `ตัดสต๊อค` | `ซ่อมปรับปรุง` |
| `queryStatusHouseList:3311` (CL5I040 result grid) | `ว่างพร้อมขาย` | `ไม่ว่าง` | `ตัดสต๊อค` | `ว่างไม่พร้อมขาย` |

The database's own column comment settles the wording: `comment on column CL_STOCK_ITEM.STOCK_STATUS is 'สถานะ Stock (0= ว่าง, 1=จอง/เช่า, 2=ตัดสต๊อค, 3= ซ่อมปรับปรุง)'` — identical in both dumps. So CL5I030's grid matches the schema and **CL5I040's wording is the outlier**.

Two screens in the same module put different Thai words on the same stored value, and the filter dropdown on CL5I030 cannot select the one value (`3`) that its own grid can display. `CL_STOCK_ITEM_CHANGE`'s schema comment (`พน.ทน สร้างเพื่อเก็บ สถานะการเปลี่ยนแปลง สถานะ stock จาก 0 เป็น 3 หรื่อ จาก 3 เป็น 0`) confirms `0 ↔ 3` is a real, tracked transition — so `3` is a live state, not a legacy value. **This is the central item for the step-8 status table, and it is a genuine user question, not a code question** (OQ-E1).

Writers of the column, all sites: `UpdateCLStockItem:2257` (hardcoded `1`), `UpdateCLStockItem:2281` (parameterised), `UpdateCLStockItem20:2308` (parameterised, plus the `SUBSTR(?,7,2)='02' AND TO_NUMBER(SUBSTR(?,2,2)) < 4` guard on a *contract number* passed as a bind), `updateCLStockItemStockStatus1:3259` (hardcoded `1`), `updateCLStockItemStockStatus0:3281` (hardcoded `0`). No CL **screen** ever passes `2` or `3`: CL5I030 writes only `0`/`1` through the two hardcoded methods. The parameterised `UpdateCLStockItem`/`UpdateCLStockItem20` do write `2`, but only when **CT** calls them (`CT3I310Action.java:1358, 1360` — §8.1); `3` is written by PC/batch (`notes/05` §3.5).

### 7.2 Status-like columns: who SETS vs who CHECKS

| Column | Values (source) | Set by | Checked by |
|---|---|---|---|
| `CL_STOCK_ITEM.STOCK_STATUS` | `0` ว่าง · `1` จอง/เช่า · `2` ตัดสต๊อค · `3` ซ่อมปรับปรุง (schema comment) | CL5I030 (`0`/`1` only, `updateCLStockItemStockStatus0/1:3259, 3281`); CT (`UpdateCLStockItem/20`, incl. `"2"`); PC, OD, DM (`updateStockStatusClStockItem:1959` ← `DM1I070_1Action:150`); 6 batch classes | CL5I030/CL5I040 grids, `queryStockStatusList` dropdown (**cached at app startup**, `NhaServletContextListener:334`), RE/CT booking availability |
| `CL_STOCK_ITEM.DELETE_FLAG` | `'Y'` = ถูกลบจาก MM แล้ว (schema comment) | CL5I040 (`updateFlagDeleteClStockItem:3369`), CL5I010 cascade step 2.25 (`:2670-2673`), SAP MM sync | every stock query must filter it; unfiltered joins on the natural key fan out (§2.3) |
| `CL_STOCK_ITEM.RENT_FLAG` | `I` = หารายได้ · `G` = รัฐสวัสดิการ (schema comment) | **no set-site in either CL file** | not read in CL either — set and read outside the module. OQ-E11 |
| `CL_PROJECT.PROJ_STATUS` | `00` Presale · `01` โครงการใหม่ รอจับสลาก · `02` กำลังดำเนินการจับสลาก · `03` เปิดให้ทำสัญญานอกสถานที่ · `04` เปิดให้ทำสัญญา · `77` คืนพื้นที่ · `88` Sunk Cost · `99` โครงการที่ยกเลิก (schema comment) | **only** `updateProjStatusClProject:2168` → hardcoded `'02'`, guarded `and proj_status in ('00','01')`, called from **RD** (`RD1I010_1_1Action:127`). CL screens never set it. | `cl1I020QueryTbClProject:836` search filter; indexed `INX_CL_PROJECT_5` |
| `CL_PROJECT.INTERFACE_STATUS` | **not a status** — `รหัสโครงจากระบบเก่า OLD_PROJECT` (schema comment) | not set in CL | `cl1I020QueryTbClProject:854, 906-913` uses it to look the old project up by name (`queryProjectName:941`); indexed `IN2CL_PROJECT`. Rename it in the new model. |
| `CL_PROJECT.GO_LIVE_FLAG` | schema comment records a **redefinition**: old = `null` ยังไม่พร้อมใช้งาน / `Y` ใช้งานในระบบ FE; new (ทน. แก้ไข) = `null` ระหว่างก่อสร้าง / `Y` ก่อสร้างแล้วเสร็จ / `A` ส่งมอบแล้ว / `S` บรรจุเข้าอยู่อาศัยแล้ว / `C` ยกเลิกโครงการ | not set in either CL file | a genuine dual meaning — historical rows may carry the old semantics. OQ-E12 |
| `CL_CANCEL_PROJ.CANCEL_STATUS` | `1` ยกเลิกก่อสร้าง · `2` ปรับลดหน่วย (schema comment, and `decode(...)` at `queryCancelProject:750`) | CL1I022_1 — taken straight from the form field `cancelType` (`CL1I022_1Action.java:73, 106`), inserted by `InsertClCancelProj:3866-3875`; **never updated afterwards** (`UpdateProjCancelDoc:3838` does not touch it) | `queryCancelProject:750` display only |
| `CL_BANK.DELETE_FLAG` | whatever SAP sends | `cl1I050SaveClBank:938` — `obj.setDeleteFlag(outputRowBean.getDelflag())`, straight from the BAPI payload, unvalidated | `cl1I050QueryClBank:1935` |
| `CL_PROJECT.PROJ_TYPE` / `SUB_PROJ_TYPE` | `SUB_PROJ_TYPE`: `01` เอื้อ · `02` เคหะชุมชน · `03` ปรับปรุงชุมชน · `04` Package1 · `05` เช่ารัฐสวัสดิการ · `06` เช่าหารายได้ (schema comment) | CL1I020 | `V_CL_PROJ_TYPE`, indexed `INX_CL_PROJECT_6` / `INX_CL_PROJ_TYPE` |

`updateProjStatusClProject`'s javadoc (`CLCtrlBean:2160-2163`) says *"จะทำการปิดแค่ครั้งเดียว (change from 01 to 02)"* and quotes `... and proj_status = '01'` — but the live SQL accepts `in ('00','01')` (`:2177`). A Presale project (`00`) can therefore be jumped straight to `02` without ever passing through `01`.

### 7.3 `CT_STATUS_CODE` active-contract set

`queryCountIsActive:2369-2370`: `select count(*) ... from ct_contract where material_number = '...' and CT_STATUS_CODE in ('A01', 'A03', 'A05')`. This is the correct spelling of the "contract still active" test. Contrast `notes/05` §2, where CL5I030 writes the same intent as `(!x.equals("A01") || !x.equals("A03") || !x.equals("A05"))`, a tautology that is always true. Same three codes, one screen gets it right and the other does not.

### 7.4 Other literals

- `CLQueryUtils:42-43` — `TABLE_NAME_CL_CANCEL_PROJ = "CL_CANCEL_PROJ"`, `TABLE_NAME_PM_MAPPING_BANK = "PM_MAPPING_BANK"`: the two tables addressed by name through `CL_RUNNING`.
- `CLQueryUtils:45` — `SQL_COUNT_CURRENT_MESSAGE = "Select Count(*) From CL_ALERT_MESSAGE Where ? Between START_DATE And STOP_DATE"`: the alert popup trigger (`notes/05` §4).
- `CL_STOCK_ITEM.MAT_TYPE` (schema comment): `ZREN` = สินค้าบ้าน/อาคารเช่า, `ZSEL` = สินค้าบ้าน/อาคารเช่าซื้อ, `Z050` = ที่ดินแปลงว่าง-ระบุโครงการ, `Z060` = พื้นว่างให้เช่า.
- `CL_STOCK_ITEM.DELETE_FLAG = 'Y'` = "ถูกลบจาก MM แล้ว" (schema comment) — written by CL5I040 (`updateFlagDeleteClStockItem:3369`) and by the CL5I010 cascade step 2.25 (`:2670-2673`).
- `CL_AMPHUR` join convention: `CL_LOCATION` rows with `AMP_CODE = '00'` are provinces (`queryClBusinessPlace:67`, commented; live equivalent in the same method).

---

## 8. Lookup / LOV queries and who consumes them

`CLQueryUtils` is the system's master-data lookup library. Methods that exist purely to fill a dropdown or an LOV popup:

| Method | Table | Returns |
|---|---|---|
| `queryLOCATION:554` | `CL_LOCATION` | จังหวัด/อำเภอ — `LOC_NAME` (the field other modules must read; not `provName`/`ampName`) |
| `queryAMPHUR:1676` | `CL_AMPHUR` + `CL_PROVINCE` | อำเภอ by province |
| `queryTITLE:1726` | `CL_TITLE` | คำนำหน้าชื่อ |
| `queryNHA:1627` | `CL_NHA` | ข้อมูล กคช. |
| `queryClBusinessArea:1774` | `CL_BUSINESS_AREA` | Business Unit |
| `queryClBusinessPlace:56` | `CL_BUSINESS_PLACE` + `CL_BUSINESS_AREA` + `CL_LOCATION` | หน่วยงาน |
| `queryClModel:1838` / `querySUBMODEL:1886` | `CL_MODEL` / `CL_SUB_MODEL` | แบบบ้าน / ทำเล-ชั้น |
| `cl1I050QueryClBank:1935` | `CL_BANK` | ธนาคาร + สาขา (both from one table) |
| `queryClHoliday:2059` | `CL_HOLIDAY` + `CL_PROJECT` | วันหยุด |
| `queryClAccountByCondition:2138` | `CL_ACCOUNT` | รหัสบัญชี |
| `queryOrganizaByCondition:2183` | `FW_ORGANIZATION` + `CL_BUSINESS_PLACE` | หน่วยงาน (FW) |
| `queryStockStatusList:3139` | `CL_STOCK_ITEM` + `CT_CONTRACT` | the STOCK_STATUS dropdown |
| `cl1I020QueryTbClStdModelByCondition:966` / `...StdSubModel...:1004` | `CL_STD_MODEL` / `CL_STD_SUB_MODEL` | PS standard codes |

### 8.1 `CLQueryUtils` is called from six other modules — the step-7 note is wrong

Counting `CLQueryUtils.` call sites under `nhaWEB/src` by owning package: **cl 75, ct 8, ajx 5, pm 5, od 1, process 1, servlet 1**.

Named sites for step 7 to expand:

- `nha/ct/action/CT3I310Action.java:513, 624, 767, 860, 1007, 1105` — `CLQueryUtils.UpdateCLStockItem(materialNumber, conn)`; `:1358` `UpdateCLStockItem20(materialNumber, "2", contractNo, dmStatusCode)`; `:1360` `UpdateCLStockItem(materialNumber, "2")`. **CT writes `CL_STOCK_ITEM.STOCK_STATUS` through CL's own utility class**, on CL's behalf, passing its own connection.
- `nha/od/action/query/utils/ODQueryUtils.java:2105` — `cl1I050QueryClBank(...)` (already known from step 4).
- `nha/pm/action/PM2P100_3Action.java:941`, `PM2P090_3Action.java:943`, `PM2I030_6Action.java:954` — `queryBpCodeByProjectCode`; `PreparePM2I030_1Action.java:100` — `queryClAccountByCondition`.
- `nha/ajx/action/ThaiIDCardInformationAction.java:103, 121, 138, 177, 210` — the whole MOI smart-card linkage runs on CL tables (`CL_LINKAGE_CONFIG`, `CL_LINKAGE_TRAN_LOG`, `CL_LINKAGE_TRAN_LOGIN`, `FW_USER`, `INITIAL_PROGRAM_CONFIG`) but lives in module `ajx`, not CL.
- `nha/process/utils/ProcessDepositToCashUtils.java:265` — **batch** calls `queryBpCodeByProjectCode(conn, projectCode)`.
- `nha/servlet/listener/NhaServletContextListener.java:334` — `queryStockStatusList()` is executed once at **application startup** and cached; this is why CL5I030's status dropdown does not reflect a mid-day data change.

---

## 9. Join pairs

Distinct equality predicates extracted from live (non-commented) SQL literals. The recurring spine:

| Pair | Occurrences | Where |
|---|---|---|
| `CT_CONTRACT.contract_id = <child>.contract_id` | 12 | every CT child table in the two cascades |
| `PM_COST_CTR.ND_CODE = PM_PROFIT_CTR.pr_code` | 6 | the org-scope subquery in `queryClProject:392-400` and `queryCancelProject:481` |
| `CL_COUNTER_PAYMENT_CHANNEL.BP_CODE = CL_BUSINESS_PLACE.BP_CODE` | 4 | all four CL2I010 queries |
| `CL_PROJECT.bp_code = CL_BUSINESS_PLACE.bp_code` → `.ba_code = CL_BUSINESS_AREA.ba_code` | 2 each | `queryClProject:673`, `queryCancelProject:754` |
| `CL_PROJECT.proj_type = V_CL_PROJ_TYPE.proj_type` / `sub_proj_type` / `plan_proj_type` (all `(+)`) | 2 each | same two methods |
| `CL_PROJECT.sale_agency = CL_BUSINESS_PLACE.bp_code`, `.post_agency = CL_BUSINESS_PLACE.bp_code` | 2 each | same two methods |
| `CT_CONTRACT.proj_id = CL_STOCK_ITEM.proj_id`, `CT_CONTRACT.material_number = CL_STOCK_ITEM.cl_material_no` | 2 | `queryStockStatusList`, `queryStatusHouseList` |
| `CT_CONTRACT.ct_status_code = CT_STATUS.ct_status_code`, `.cust_status_code = CUST_STATUS.cust_status_code`, `.title_id1 = CL_TITLE.title_code`, `.dm_status_code = DM_STATUS.dm_status_code`, `.ct_change_code = CT_CHANGE_STATUS.ct_change_code` | 1 each | `queryAlertMessage2`, `queryStatusHouseList` |
| `CL_PROJECT.user_update = FW_USER.userid (+)`, `CL_CANCEL_PROJ.USER_ID = FW_USER.USERID` | 1 each | `queryClProject:674`, `queryCancelProject` |
| `CL_PROJECT.DEPT_CODE = CL_DEPT_ORDER.DEPT_CODE (+)` | 1 | `queryAlertMessage2:382` |
| `CT_CONTRACT.DEPT_CODE = CL_DEPT_ORDER.DEPT_CODE (+)` | 1 | `queryAlertMessage2:432` |
| `V_CONTRACT_LEASE` ⋈ `V_CL_PROJECT` on `proj_id`, then ⋈ `CL_SUB_MODEL` on `(proj_id, sub_model_id)` and ⋈ `CL_MODEL` on `(proj_id, model_code)` — the only `INNER JOIN` syntax in the file | 1 | `queryAlertMessage2:468-471` |

Note the `CL_STOCK_ITEM` join in `queryStatusHouseList` is `ct.material_number = st.cl_material_no` — the PK-to-PK join, which is safe. The dangerous shape (`PROJ_ID + MODEL_CODE + HOUSE_NO`) appears only in the re-key cascades, where duplicate `DELETE_FLAG='Y'` twins make it fan out.

### 9.1 Two defective predicates

- `queryClProject:673` and `queryCancelProject:754` open their WHERE with **`x.PROJ_ID = x.PROJ_ID`** instead of `1=1`. Harmless in effect — `PROJ_ID` is the declared PK so it is never null — but it defeats index selection and it is the kind of line that misleads the next reader into thinking there is a self-join.
- `queryClProject:396-397` builds a subquery whose FROM list is `pm_cost_ctr a, pm_profit_ctr b, cl_business_place c, cl_business_area a` — **the alias `a` is declared twice**, then `a.ND_CODE`, `a.co_code` and `a.ba_code` are all referenced. Oracle resolves this to ORA-00918 (column ambiguously defined). The branch is reached when the logged-in user's scope is `BP_CODE_CENTER`, i.e. for head-office users. OQ-E3.

---

## 10. Other modules' write methods that live inside CL's session bean

`CLCtrlBean` is not only CL's persistence layer; five of its public methods exist solely to serve other modules. Step 7(b) should record these as **inbound** edges (another module reaching into CL) even though the code sits in CL.

| Method | Table written | Called from |
|---|---|---|
| `saveClStockItemPC5I030:1741` | `CL_STOCK_ITEM` | `PC5I030_1Action.java:338`, `PC5I050_1Action.java:361` |
| `deleteClStockItem:1787` | `CL_STOCK_ITEM` (**physical**) | `PC5I030Action.java:66`, `PC5I050Action.java:63`, `PC5I060Action.java:63` |
| `saveClModelRE1P060:2090` | `CL_MODEL` | `RE1P060Action.java:191` |
| `updateStockStatusClStockItem:1959` | `CL_STOCK_ITEM.STOCK_STATUS` | `DM1I070_1Action.java:150` |
| `updateProjStatusClProject:2168` | `CL_PROJECT.PROJ_STATUS` | `RD1I010_1_1Action.java:127` |
| `saveTbBapiZarI016Log:2226` | `BAPI_ZAR_I_016_LOG` | `bapiUtil/zar/CallBapiZar.java:1545, 1636, 1733` (2 more commented at `:2516, 2621`) |
| `saveFwOrganization:2263` | `FW_ORGANIZATION` (**outbound** — CL writing FW) | `CL1I090Action.java:64`, `CL1I090_1Action.java:60` |

And one that is dead: **`saveStockStatusCT5I010:2119` has zero callers** anywhere in the tree. Its optimistic-lock guard is commented out as well (`:2149-2150`, `//sessionContext.setRollbackOnly(); //throw new RowWasUpdatedException("key มีการ update ไปก่อนหน้านี้แล้ว")`), so if it were ever re-wired it would silently overwrite concurrent edits.

---

## 11. Commented-out logic in the data layer

Inventory continues the step 2–5 numbering with an `E-` prefix (data layer).

| # | Where | What it did | Business consequence |
|---|---|---|---|
| E-1 | `CLCtrlBean.saveClProject:706-760` | The **entire** `saveClProject(ClProjectBean, List)` method — insert/update `CL_PROJECT` and loop `saveCLProjectItemChilden` over `CL_PROJECT_ITEM` children | `CL_PROJECT_ITEM` was never deployed (§1.5). Project saving moved to `cl1I020SaveTbClProject:1505`. The `ClProjectItem` entity, its PK class and `saveCLProjectItemChilden:762` are all orphaned. |
| E-2 | `CLCtrlBean.saveClModel:806, 813, 820-826` | The `home.create` / `findByPrimaryKey` calls in all three branches | Method NPEs on every call (§2.3). CL1I030 cannot save. |
| E-3 | `CLCtrlBean.findByPrimaryClModel:787-792` | `obj = home.findByPrimaryKey(modelCode)` and the setters | Always returns an empty bean; CL1I030_1 opens blank. |
| E-4 | `CLCtrlBean.findByPrimaryClProject:698` | `bean.setLastDate(obj.getLastDate())` — the only line that copied anything out of the found entity | Method finds the row, discards it, returns an empty bean. No live callers. |
| E-5 | `CL1I040Action.java:68`, `CL1I040_1Action.java:143` | The **call site** `cLLocal.saveCLSubModel(bean)` (replaced by `null`) | CL1I040 ทำเล/ชั้น silently saves nothing — no error, no message. |
| E-6 | `CLCtrlBean.cl1I020SaveTbClProject:1533-1534, 1564-1565` | `obj.setPermitNo(...)` / `obj.setPermitDate(...)` on both the insert and update branches | `CL_PROJECT.PERMIT_NO` / `PERMIT_DATE` are never written by the project screen, on either path. If the form still shows them, they are display-only. |
| E-7 | `CLCtrlBean.saveClStockItemPC5I030:1773-1774` | `obj.setUserId(...)` / `obj.setLastDate(...)` | PC5I030's stock write leaves no audit trail — the row's last editor and timestamp keep their previous values. |
| E-8 | `CLCtrlBean.saveStockStatusCT5I010:2149-2150` | `setRollbackOnly()` + `throw new RowWasUpdatedException("key มีการ update ไปก่อนหน้านี้แล้ว")` | Optimistic locking disabled. Moot today (no callers), a landmine if re-wired. |
| E-9 | `CallBapiZar.java:2516, 2621` | Two of five `saveTbBapiZarI016Log(...)` calls | `BAPI_ZAR_I_016_LOG` is an incomplete record of BAPI_ZAR_I_016 calls — do not treat it as an audit source. |
| E-10 | `CLQueryUtils.queryClBusinessPlace:65-67` | An earlier `SELECT A.*, B.BA_NAME, C.LOC_NAME FROM CL_BUSINESS_PLACE A left outer join CL_BUSINESS_AREA B ... left outer join CL_LOCATION C ON A.BP_PROVINCE = C.PROV_CODE AND C.AMP_CODE = '00'` | Documents the `AMP_CODE='00'` = province convention explicitly; the live query keeps the convention but no longer says so. |
| E-11 | `CLQueryUtils.queryOrganizaByCondition:2191-2193` | The plain `select org_code, org_name, org_abbr, bp_code from fw_organization where 1=1` | Superseded by the joined version; no behaviour change. |
| E-12 | `CLQueryUtils.CL2I010QueryTable:1241` | `sql.append(" where bp.BP_CODE = ? and cpc.MAC_ADDRESS = ? ")` | A MAC-address filter the CL2I010 list no longer offers. |
| E-13 | `CtrlUtils.java:316, 319` | `getCLConnection()` and `gen = getCL().genSequence(Sequence)` | The common sequence helper is disabled; callers must reach `genSequence` through a session bean instead. |
| E-14 | `CLQueryUtils.processUpdateSubModelHouse` | **Step 2.4 is absent** (`:2851` jumps to `:2863`) with no remark | One table in the CL5I020 re-key cascade is not being re-keyed and nothing records which. See OQ-E4. |

---

## 12. Open Questions (data layer)

Genuine user/owner decisions only. Numbered `OQ-E*` to continue the step 2–5 series.

| # | Question |
|---|---|
| OQ-E1 | `CL_STOCK_ITEM.STOCK_STATUS` wording. The DB comment and CL5I030 say `1` = `จอง/เช่า`, `3` = `ซ่อมปรับปรุง`; CL5I040's grid says `1` = `ไม่ว่าง`, `3` = `ว่างไม่พร้อมขาย`, and adds `พร้อมขาย`/`ไม่พร้อมขาย` to `0`. Same stored values, two vocabularies. Which wording do the users want on screen, and does `ว่างไม่พร้อมขาย` mean something operationally different from `ซ่อมปรับปรุง`? |
| OQ-E2 | `CL1I050`'s bank sync empties `CL_BANK` before reloading from SAP (`CLCtrlBean:917`). Is `CL_BANK_BAK` (present on the live server) the manual undo for this? Should the new implementation keep wipe-and-reload, or move to upsert + `DELETE_FLAG`? |
| OQ-E3 | `queryClProject:396-397` has a duplicate table alias and cannot execute. That branch is the head-office (`BP_CODE_CENTER`) scope. Do head-office users currently get an error on ค้นหาโครงการ, or does the screen never reach that branch? |
| OQ-E4 | What was step 2.4 of the CL5I020 sub-model re-key cascade? A table is being missed and the code does not say which. |
| OQ-E5 | `CL_MODEL.MODEL_ID` / `CL_SUB_MODEL.SUB_MODEL_ID` come from Oracle sequences while `CL_ALERT_MESSAGE.SEQ` comes from the `CL_RUNNING` table. Should the migration standardise on one, and does any downstream report depend on the id being gap-free? (Sequence numbers are burned by abandoned grid rows — §4.3.) |
| OQ-E6 | `CL_MODEL` / `CL_SUB_MODEL` carry **two** enforced identities each — PK `(PROJ_ID, MODEL_ID)` and unique index `(PROJ_ID, MODEL_CODE)`. `CL_STOCK_ITEM` joins on `MODEL_CODE`, `CT_CONTRACT` on `MODEL_ID`. Both work today; which one should the new system expose to users as *the* แบบบ้าน identifier? |
| OQ-E7 | `deleteClStockItem` (used by PC5I030/PC5I050/PC5I060) deletes every material number in the request if **any one** of them exists. Is the intended behaviour "delete only the ones that exist", or is the multi-row form never used with a mixed list? |
| OQ-E8 | The CL5I010/CL5I020 re-key cascades are not atomic (§6.2). If a cascade has ever half-completed in production, are there `CT_CONTRACT` / `PC_*` rows still pointing at an old `MODEL_ID`? A reconciliation query should be run before migration. |
| OQ-E9 | Four master tables have **no** declared key: `CL_BUSINESS_PLACE`, `CL_LOCATION`, `CL_AMPHUR`, `CL_PROVINCE`. Uniqueness holds only while every write goes through the EJB. Do duplicates exist today? (See §13 for the verify-pack query.) |
| OQ-E10 | `FW_ORGANIZATION` is maintained from CL1I090 including physical delete. Is that intentional ownership, or should the new system move it to an admin/framework screen? |
| OQ-E11 | `CL_STOCK_ITEM.RENT_FLAG` (`I` หารายได้ / `G` รัฐสวัสดิการ) is neither written nor read anywhere in CL. Which screen owns it, and does the new CL5I030/CL5I040 need to display it? |
| OQ-E12 | `CL_PROJECT.GO_LIVE_FLAG` has been redefined once already (the schema comment records both the old and the new meaning). Historical rows may still carry the old semantics. Which meaning applies to rows written before the change, and is there a cut-off date? |
| OQ-E13 | `updateProjStatusClProject` is the only writer of `CL_PROJECT.PROJ_STATUS` in CL, it hardcodes `'02'`, and it is called from **module RD**. Codes `03`, `04`, `77`, `88`, `99` therefore have no setter anywhere in CL. Who moves a project to เปิดให้ทำสัญญา (`04`) or ยกเลิก (`99`) today? |

---

## 13. Carry-forward

**To step 7 (batch + cross-module).**
The `CLQueryUtils.` sweep is done — counts and named sites are in §8.1; six modules plus batch and the servlet listener call it. `CLCtrlBean`'s cross-module methods are in §10. Still to do in step 7: the reverse direction (other modules' QueryUtils touching CL *tables* directly, without going through CL code) and the `nha/process/` sweep beyond the one hit already found (`ProcessDepositToCashUtils.java:265`).

**To step 8 (synthesis + state-model decision).**
§7.1 and §7.2 are the deciding evidence: `CL_STOCK_ITEM.STOCK_STATUS` **is** a real status column with a real `0 ↔ 3` transition (confirmed by `CL_STOCK_ITEM_CHANGE`'s own schema comment), so a state diagram is justified — but the labels are contested and CL is not its only writer. Recommend: draw the diagram, label the nodes with the code value first and the schema-comment Thai underneath (CL5I040's wording goes in a footnote, not on the node), and mark every transition with its actor (CL5I030, CT, PC, OD, DM, batch). §7.2 additionally gives step 8 its full status-code table — `PROJ_STATUS` (8 codes, one setter, owned by RD), `CANCEL_STATUS`, `DELETE_FLAG`, `GO_LIVE_FLAG` (dual meaning), `RENT_FLAG` (orphan) — plus the fact that `INTERFACE_STATUS` is not a status at all.
Impact-ordered additions to the commented-out list: E-1, E-2/E-3/E-5 (CL1I030 and CL1I040 are dead at the persistence layer, not just at the menu), E-6, E-7.
New defects for the impact list: the `CL_BANK` wipe (§5 #12), the `deleteClStockItem` fan-out (§5 #18), the three cascade bugs (§3.4), the two defective join predicates (§9.1).

**To step 9 (diagrams).**
The ER diagram should show: `CL_PROJECT` 1—n `CL_MODEL` / `CL_SUB_MODEL` / `CL_STOCK_ITEM` (join columns as in §9), `CL_BUSINESS_PLACE` n—1 `CL_BUSINESS_AREA`, `CL_BANK` self-contained (bank+branch), `CL_CANCEL_PROJ` 1—n `CL_CANCEL_PROJ_H`. Draw the three real FKs (`CL_MODEL`, `CL_SUB_MODEL`, `CL_STOCK_ITEM` → `CL_PROJECT.PROJ_ID`) as solid; every other relationship in the diagram is **application-enforced only** — the whole database declares just 18 foreign keys, and these three are the only ones on a CL table.

**To step 10 (technical HTML), §5 ฐานข้อมูล.**
Use §1 as the table list. The "missing from schema" warn box must say the three tables are missing from the **database**, not merely from the dump, and must state the opposite for the three views and two sequences (present in the DB, absent from a table-only dump). Section 7 Logic ที่ถูกปิด takes §11.

**To step 11 (user HTML), §4.1 verify pack.**
Add to the queries already listed in the plan:

```sql
-- OQ-E1: how many rows actually sit in each status
select stock_status, count(*) from cl_stock_item
 where nvl(delete_flag,'N') <> 'Y' group by stock_status order by 1;
-- OQ-E9: the four keyless master tables -- any duplicates?
select 'CL_BUSINESS_PLACE' t, count(*) c, count(distinct bp_code) d from cl_business_place
union all select 'CL_LOCATION', count(*), count(distinct loc_code) from cl_location
union all select 'CL_PROVINCE', count(*), count(distinct prov_code) from cl_province
union all select 'CL_AMPHUR', count(*), count(distinct prov_code||'|'||amp_code) from cl_amphur;
-- OQ-E6: both identities are enforced -- confirm they stay 1:1 in the data
select count(*) total, count(distinct proj_id||'|'||model_code) by_code,
       count(distinct proj_id||'|'||model_id) by_id from cl_model;
-- CL_STOCK_ITEM natural-key duplicates (the DELETE_FLAG='Y' twins)
select count(*) total, count(distinct proj_id||'|'||model_code||'|'||house_no) by_natural
  from cl_stock_item;
-- OQ-E2: current size of CL_BANK vs its backup
select 'CL_BANK' t, count(*) c from cl_bank
union all select 'CL_BANK_BAK', count(*) from cl_bank_bak;
-- OQ-E8: contracts pointing at a model that no longer exists
select count(*) from ct_contract c where not exists
 (select 1 from cl_model m where m.proj_id = c.proj_id and m.model_id = c.model_id);
-- confirm the three dead tables really are absent
select owner, object_name, object_type from all_objects
 where object_name in ('CL_BANK_BR','CL_EMP','CL_PROJECT_ITEM');
```

The `CL_MESSAGE` dump (`msg_code`, `msg_desc`) stays a step-11 deliverable — §1.2 confirms the table exists and holds 7 columns, and `NhaAction.handleException` resolves from it.

**Correction to apply to the plan text itself.** Step 6's bullet says five write paths; there are seven (§3). Step 6's "Step 5 additions" paragraph says `CLCtrlBean.java:2018` is the only `setRollbackOnly()`; there are sixteen (§0 C-2). Both are corrected in the plan file alongside this note.
