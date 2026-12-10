---
name: update-dev-progress-jira
description: Sync NHA_Dev_progress.xlsx with the [DEV] NHA Front-End Jira board (project NHADEV) - update each task's Status, set CR/Defect from the subject, and append NEW-box tasks assigned to Patinan Piriyanont. Also handles REF_ID verification/correction against Jira issue descriptions. Use when asked to review/update dev progress, refresh the progress file from Jira, check what changed on the board, or verify/fix REF_ID values.
---

# Update NHA dev progress from Jira

Syncs `NHA_Dev_progress.xlsx` (repo root, `Sheet1`) with the **[DEV] NHA Front-End** board.

**Only the `Subject`, `Status` and `CR/Defect` columns are ever written.** `Subject` is filled with
the Jira summary verbatim (skipped if the sheet has no such column). `Complexity`, `Dev`, `BA`, and
`Remark` hold human-maintained data — never modify them, including on rows you add.

## Fixed values

| | |
|---|---|
| Jira site | `locustelecom.atlassian.net` |
| cloudId | `d85f538a-3a7b-471d-bf50-5406ac21ccd5` |
| Project | `NHADEV` |
| Target dev | `Patinan Piriyanont` |
| Sheet columns | located by header text, not position — the script needs `Task`, `REF_ID`, `CR/Defect`, `Status` and exits if any is missing |

## Rules

1. **NEW box + assignee is Patinan Piriyanont** → Status `NEW`. If the task is not in the file yet,
   append a row for it.
2. **NEW box + any other assignee (or unassigned)** → ignore completely. BA has not finished
   creating those tasks, so they are not dev work yet. Do not add them, do not touch them if
   they somehow already exist in the file.
3. **Any other box** → write the real current status.
4. **CR/Defect** → `Defect` if the task subject contains the word "Defect", otherwise `CR`.

### Status mapping

The sheet uses short labels, not raw Jira status names:

| Jira status | Sheet value |
|---|---|
| `NEW` | `NEW` |
| `[DEV] ASSIGNED` | `Assigned` |
| `[DEV] IN PROGRESS` | `In progress` |
| `[DEV] FIXED` | `Fixed` |
| `[BA] Waiting for BA Testing` | `Waiting for BA Testing` |
| `[BA] TESTING` | `BA Testing` |
| `[DEV] Waiting to Deploy` | `Waiting to Deploy` |
| `DEPLOYED / CLOSED` | `Deployed` |
| `NOTE`, `REJECTED / CANCELED` | not tracked — leave the row untouched |

If a status appears that is not in this table, leave the row alone and report it — do not guess a
mapping.

## Steps

1. Back up the file first:
   ```bash
   cp NHA_Dev_progress.xlsx "$SCRATCHPAD/NHA_Dev_progress.backup.xlsx"
   ```

2. Fetch the board. **`mcp__atlassian__searchJiraIssuesUsingJql` hard-caps every response at 5
   issue nodes** regardless of `maxResults`, and **ignores `fields`** — full `description` bodies
   always come back, which is what makes each response huge. `getJiraIssue` ignores `fields` too,
   and there are no Jira REST credentials on this machine (no env vars, no `.netrc`, no `acli`), so
   `curl` is not an option. Do not waste turns retrying `maxResults: 100`.

   Do not sweep the whole board. Three kinds of query cover everything the sync needs:

   a. **Rows already in the sheet** — read the `Task` keys out of the xlsx first, then query them in
      **5-key windows**:
      ```
      jql: project = NHADEV AND key in (NHADEV-a, NHADEV-b, NHADEV-c, NHADEV-d, NHADEV-e) ORDER BY key ASC
      ```
      Use `key in (...)`, not `key >= X AND key <= Y` — a range query once returned an empty node
      list (NHADEV-27..31) even though the issues existed. Bare `key >= N` on its own is fine.

   b. **Rule-1 additions** — one query finds every candidate, so the 107+ range needs no sweep:
      ```
      jql: project = NHADEV AND status = "NEW" AND assignee = "712020:3a418307-d8e4-47a0-b447-b151bf0fe596"
      ```
      (that accountId is Patinan Piriyanont).

   c. **Non-NEW tasks missing from the sheet** — worth reporting per "Things worth flagging" below.
      One query for the range past the sheet's last key, plus one `key in (...)` for the gaps inside
      it (keys the windows in (a) skipped because they are not sheet rows):
      ```
      jql: project = NHADEV AND status not in ("NEW", "NOTE", "REJECTED / CANCELED") AND key >= NHADEV-<first key past the sheet>
      ```

   `searchResultMode: "count"` returns a real `totalCount` for almost no tokens — use it to verify
   coverage (e.g. `project = NHADEV` gave 158 on 2026-08-17) rather than guessing.

   Responses too big to inline are **not** truncated: they are written to
   `~/.claude/projects/<project>/<session>/tool-results/mcp-atlassian-*.txt` and the path is
   returned. Parse those with `python3` — **`jq` is not installed**.

   Transcribe each batch into a small JSON file in the scratchpad as you go (crash-safe), then merge
   them into the shape `load_jira()` expects — omit `pageInfo` so the pagination warning stays quiet:
   ```json
   {"issues": {"nodes": [{"key": "NHADEV-5",
     "fields": {"summary": "...", "status": {"name": "..."},
                "assignee": {"displayName": "..."}}}]}}
   ```
   Before running the script, assert the fetched keys cover every `Task` key in the sheet.

3. Run the sync script with that merged file:
   ```bash
   python3 .claude/skills/update-dev-progress-jira/scripts/sync_progress.py \
     <saved-jira-result.json> NHA_Dev_progress.xlsx
   ```
   Add `--dry-run` first if the user wants to preview. The script prints every change as
   `Subject`/`Status`/`CR/Defect`/`ADD` lines plus a notes section, and preserves cell styling on
   new rows.

   To append a task that rule 1 does not cover (outside the NEW box, or another assignee), pass
   `--add NHADEV-40 [...]`. Added rows get their real mapped status; `Dev` stays blank even when
   Jira has an assignee, so tell the user to fill it in.

4. Report to the user in Thai: a table of status changes (old → new), the tasks added, and the
   script's notes section verbatim — especially any row whose REF_ID could not be derived.

## Things worth flagging

- **REF_ID for added rows is best-effort.** It is parsed out of the summary (`OD1I010`,
  `Module PM`, `[CS1I000]`). Summaries that do not follow the pattern get a blank cell and a note;
  tell the user which ones need filling in by hand.
- **Tasks outside the NEW box that are missing from the file are not added** — rule 1 only covers
  NEW + Patinan. Report them so the user can decide, then add the ones they pick with `--add`.
  `NHADEV-40` (`[DEV] ASSIGNED`, assignee Nitiwat) was added this way on 2026-07-31 and is now in
  the sheet. Step 2c is what finds these; the script does not report them.
- **The xlsx is often open in Excel**, which makes `wb.save()` fail with
  `PermissionError: [Errno 13]`. Check for a `~$NHA_Dev_progress.xlsx` lock file. The failure is
  clean — openpyxl cannot even open the file for writing, so the original is left intact. Ask the
  user to close Excel, then **re-run `sync_progress.py` against the live file**; do not copy a
  pre-built scratchpad copy over it, since the user may have saved their own edits on close. The
  script is idempotent, so re-running is safe.
- `Waiting for BA Testing` was introduced because the file previously recorded BA-testing tasks
  inconsistently as `Fixed` or `In progress`. Keep it distinct from `Fixed`.
- `BA Testing` (Jira `[BA] TESTING`) was added on 2026-08-14 and is deliberately a separate label
  from `Waiting for BA Testing` — BA is actively testing vs. queued for BA testing.

## REF_ID verification/correction (on request, e.g. "ตรวจสอบ REF_ID ให้ถูกต้อง")

The regular sync (steps 1-4 above) never touches REF_ID on existing rows — it only fills it in for
newly added rows, and only best-effort from the summary text. Many rows end up with a generic
`Module XX` placeholder (from summaries like `[Dev] Defect - Module PM รับชำระ เรื่อง ...`) instead
of the actual screen code, because the summary alone doesn't name a screen. When asked to check or
fix REF_ID:

1. Run the regular sync first (steps 1-4) so Status/Subject/CR-Defect are current.
2. Find candidate rows: any row whose REF_ID is `Module XX` (generic) or otherwise looks wrong —
   compare against what `extract_ref_id()` in `sync_progress.py` would derive from the Subject.
   A quick audit script (regex-extract from Subject, diff against stored REF_ID) is faster than
   opening each issue.
3. For rows flagged generic/wrong, fetch each issue's **description** (not just summary) via
   `mcp__atlassian__searchJiraIssuesUsingJql` with `fields: ["summary", "description"]` (or
   `getJiraIssue`), batching multiple keys into one JQL `key in (...)` call where possible. The
   description's "หน้าจอที่พบปัญหา" (screen where the problem was found) section names the actual
   screen code(s), e.g. `PM2I120_เปิด-ปิด การรับชำระประจำวัน` — extract just the code (`PM2I120`).
4. **One screen named → write that code as REF_ID** (e.g. `NHADEV-76` → `PM2I120`).
5. **Multiple screens named → join them with `", "` (comma + space) in a single REF_ID cell**, in
   the order they appear in the description, e.g. `NHADEV-35` →
   `CT4I010, CT4I020, CT3I060, CT3I070, CT3I200, CT8I000C, CT5I022, CT3I300, CT3I400, CT3I301, CT7Q122`.
   Do not try to guess a single "primary" screen — list all of them.
6. Back up the file first (same as step 1 of the regular sync) since this writes directly with
   openpyxl rather than through `sync_progress.py` (that script doesn't have a REF_ID-from-description
   mode). Locate the `REF_ID`/`Task` columns by header text, same as the script does.
7. Report a before → after table per task, in Thai.

This is inherently manual/best-effort — the description's screen list is read by the agent, not
parsed by a fixed regex, so always show the user what changed rather than silently trusting it.
`NHADEV-78/79/81` (fixed to `PM2I120` from human verification) and a 46-task batch
(`NHADEV-28,29,30,31,32,35,40,47,52-60,62,72-76,80,83-105`, 2026-08-11) are the precedent for this
flow — 39 got a single specific code, 7 got the comma-joined multi-screen form.
