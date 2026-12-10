#!/usr/bin/env python3
"""Sync NHA_Dev_progress.xlsx Status/CR-Defect columns from a Jira JQL search result.

Input is the JSON produced by mcp__atlassian__searchJiraIssuesUsingJql
(schema: {"issues": {"nodes": [{"key", "fields": {...}}]}}).

Rules (see SKILL.md):
  - NEW box + assignee == TARGET_ASSIGNEE  -> Status "NEW"; add the row if missing
  - NEW box + any other assignee           -> ignored entirely (BA has not finished it)
  - any other box                          -> Status mapped from the Jira status
  - CR/Defect                              -> "Defect" if the summary mentions Defect, else "CR"
  - Dev / BA columns are never written
"""

import argparse
import json
import re
import sys
from copy import copy

import openpyxl

TARGET_ASSIGNEE = 'Patinan Piriyanont'

# Jira status -> value written in the sheet's Status column
STATUS_MAP = {
    'NEW': 'NEW',
    '[DEV] ASSIGNED': 'Assigned',
    '[DEV] IN PROGRESS': 'In progress',
    '[DEV] FIXED': 'Fixed',
    '[BA] Waiting for BA Testing': 'Waiting for BA Testing',
    '[BA] TESTING': 'BA Testing',
    '[DEV] Waiting to Deploy': 'Waiting to Deploy',
    'DEPLOYED / CLOSED': 'Deployed',
}

# statuses that exist on the board but never belong in the progress sheet
IGNORED_STATUSES = {'NOTE', 'REJECTED / CANCELED'}

SHEET = 'Sheet1'

# header text -> internal name; columns are located by header so the sheet can be
# re-ordered or gain columns without silently writing into the wrong one
HEADERS = {'Task': 'task', 'REF_ID': 'ref', 'CR/Defect': 'kind', 'Status': 'status',
           'Subject': 'subject'}
# Subject is written when the column exists but is not required
OPTIONAL = {'subject'}


def locate_columns(ws):
    """Map the columns we touch to their 1-based index using the header row."""
    found = {}
    for c in range(1, ws.max_column + 1):
        label = ws.cell(1, c).value
        if isinstance(label, str) and label.strip() in HEADERS:
            found[HEADERS[label.strip()]] = c
    missing = sorted(set(HEADERS.values()) - OPTIONAL - set(found))
    if missing:
        sys.exit(f'ERROR: header row is missing column(s): {missing} - sheet layout changed')
    return found


def classify(summary):
    """CR/Defect from the task subject."""
    return 'Defect' if 'defect' in summary.lower() else 'CR'


def extract_ref_id(summary):
    """Best-effort REF_ID from a summary like '[Dev] Defect - OD1I010 ...' or '... - [CS1I000] ...'.

    Returns None when nothing plausible is found so the cell is left blank for a human.
    """
    parts = re.split(r'\s+-\s+', summary, maxsplit=1)
    rest = parts[1].strip() if len(parts) > 1 else summary.strip()
    m = re.match(r'Module\s+([A-Z]{2})\b', rest)
    if m:
        return 'Module ' + m.group(1)
    token = rest.split()[0].strip('[]') if rest.split() else ''
    # screen ids look like PM1I021 / OD1P030 / CT3I119S / PC0I030_1
    return token if re.fullmatch(r'[A-Z]{2}\d[A-Z]\d{3}[A-Z_0-9]*', token) else None


def load_jira(path):
    with open(path, encoding='utf-8') as fh:
        data = json.load(fh)
    # the MCP layer returns either {"issues": {"nodes": [...], "pageInfo": {...}}}
    # or the raw REST shape {"issues": [...], "isLast": bool}
    if isinstance(data['issues'], list):
        nodes = data['issues']
        paginated = data.get('isLast') is False
    else:
        nodes = data['issues']['nodes']
        paginated = data['issues'].get('pageInfo', {}).get('hasNextPage', False)
    if paginated:
        print('WARNING: Jira result is paginated - re-fetch with a larger maxResults', file=sys.stderr)
    issues = {}
    for node in nodes:
        f = node['fields']
        issues[node['key']] = {
            'status': f['status']['name'],
            'assignee': (f.get('assignee') or {}).get('displayName'),
            'summary': f['summary'],
        }
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('jira_json', help='saved mcp__atlassian__searchJiraIssuesUsingJql result')
    ap.add_argument('xlsx', help='path to NHA_Dev_progress.xlsx')
    ap.add_argument('--dry-run', action='store_true', help='report changes without saving')
    ap.add_argument('--add', nargs='*', default=[], metavar='KEY',
                    help='also append these issue keys (e.g. NHADEV-40) even though they fall '
                         'outside the NEW-box + target-dev rule')
    args = ap.parse_args()

    issues = load_jira(args.jira_json)
    wb = openpyxl.load_workbook(args.xlsx)
    ws = wb[SHEET]
    col = locate_columns(ws)
    COL_TASK, COL_REF, COL_KIND, COL_STATUS = col['task'], col['ref'], col['kind'], col['status']
    COL_SUBJECT = col.get('subject')

    changes, warnings = [], []
    in_file = set()

    # --- pass 1: update Status / CR-Defect on rows already in the sheet ---
    for r in range(2, ws.max_row + 1):
        key = ws.cell(r, COL_TASK).value
        if not key:
            continue
        key = str(key).strip()
        in_file.add(key)

        issue = issues.get(key)
        if issue is None:
            warnings.append(f'{key}: in sheet but not returned by Jira - left untouched')
            continue
        if issue['status'] in IGNORED_STATUSES:
            warnings.append(f"{key}: Jira status '{issue['status']}' - left untouched")
            continue
        if issue['status'] not in STATUS_MAP:
            warnings.append(f"{key}: unmapped Jira status '{issue['status']}' - left untouched")
            continue
        # a NEW-box task assigned to someone else is not ours to track
        if issue['status'] == 'NEW' and issue['assignee'] != TARGET_ASSIGNEE:
            warnings.append(f"{key}: NEW box, assignee {issue['assignee']!r} - left untouched")
            continue

        want_status = STATUS_MAP[issue['status']]
        if ws.cell(r, COL_STATUS).value != want_status:
            changes.append(('Status', key, ws.cell(r, COL_STATUS).value, want_status))
            ws.cell(r, COL_STATUS).value = want_status

        want_kind = classify(issue['summary'])
        if ws.cell(r, COL_KIND).value != want_kind:
            changes.append(('CR/Defect', key, ws.cell(r, COL_KIND).value, want_kind))
            ws.cell(r, COL_KIND).value = want_kind

        if COL_SUBJECT and ws.cell(r, COL_SUBJECT).value != issue['summary']:
            changes.append(('Subject', key, ws.cell(r, COL_SUBJECT).value, issue['summary']))
            ws.cell(r, COL_SUBJECT).value = issue['summary']

    # --- pass 2: append rows that belong in the sheet but are not there yet ---
    # automatic: NEW-box tasks assigned to the target dev; plus anything named with --add
    to_add = {k for k, i in issues.items()
              if i['status'] == 'NEW' and i['assignee'] == TARGET_ASSIGNEE and k not in in_file}
    for key in args.add:
        if key in in_file:
            warnings.append(f'--add {key}: already in the sheet - not added again')
        elif key not in issues:
            warnings.append(f'--add {key}: not returned by Jira - not added')
        elif issues[key]['status'] not in STATUS_MAP:
            warnings.append(f"--add {key}: status '{issues[key]['status']}' is not tracked - not added")
        else:
            to_add.add(key)
    missing = sorted(to_add, key=lambda k: int(k.split('-')[1]))
    template = ws.max_row  # copy styling from the last existing data row
    row = ws.max_row
    for key in missing:
        issue = issues[key]
        row += 1
        for c in range(1, ws.max_column + 1):
            dst = ws.cell(row, c)
            dst._style = copy(ws.cell(template, c)._style)
            dst.value = None
        ref = extract_ref_id(issue['summary'])
        ws.cell(row, COL_TASK).value = key
        if COL_SUBJECT:
            ws.cell(row, COL_SUBJECT).value = issue['summary']
        ws.cell(row, COL_REF).value = ref
        ws.cell(row, COL_KIND).value = classify(issue['summary'])
        status = STATUS_MAP[issue['status']]
        ws.cell(row, COL_STATUS).value = status
        # Complexity / Dev / BA / Remark are deliberately left blank
        ws.row_dimensions[row].height = ws.row_dimensions[template].height
        changes.append(('ADD', key, None, f"{ref or '(no REF_ID)'} / {classify(issue['summary'])} / {status}"))
        if ref is None:
            warnings.append(f'{key}: could not derive REF_ID from summary - fill in manually')

    if changes and not args.dry_run:
        wb.save(args.xlsx)

    print(f'{"DRY RUN - " if args.dry_run else ""}{len(changes)} change(s)')
    for kind, key, old, new in changes:
        print(f'  {kind:9} {key:12} {old!r} -> {new!r}' if kind != 'ADD'
              else f'  {kind:9} {key:12} {new}')
    if warnings:
        print(f'\n{len(warnings)} note(s):')
        for w in warnings:
            print('  ' + w)


if __name__ == '__main__':
    main()
