import re, sys, glob, os
import xml.etree.ElementTree as ET
from collections import Counter

BASE = "/mnt/d/workspace/WorkspaceNHA/nha-frontend/Spec/SA/cl/CL_module"
fails = []
def ok(msg):   print("PASS  " + msg)
def bad(msg):  print("FAIL  " + msg); fails.append(msg)

HTMLS = ["CL_module_SA.html", "CL_module_SA_user.html"]

# 1. leftover placeholders
for h in HTMLS:
    txt = open(os.path.join(BASE,h), encoding="utf-8").read()
    n = txt.count("{{SVG")
    (ok if n==0 else bad)(f"{h}: leftover {{{{SVG placeholders = {n}")
    n2 = len(re.findall(r"\{\{[A-Z_]+\}\}", txt))
    (ok if n2==0 else bad)(f"{h}: leftover any {{{{...}}}} placeholders = {n2}")

# 2. marker ids unique per file  (all id= attributes)
for h in HTMLS:
    txt = open(os.path.join(BASE,h), encoding="utf-8").read()
    ids = re.findall(r'\sid="([^"]+)"', txt)
    dup = [k for k,v in Counter(ids).items() if v>1]
    (ok if not dup else bad)(f"{h}: {len(ids)} id= attrs, duplicates = {len(dup)} {dup[:10]}")
    # marker ids specifically
    mids = [i for i in ids if i.lower().startswith(("marker","arrow"))]
    dupm = [k for k,v in Counter(mids).items() if v>1]
    (ok if not dupm else bad)(f"{h}: {len(mids)} marker/arrow ids, duplicates = {len(dupm)} {dupm[:10]}")

# 3. every .drawio and .svg parses as XML
files = sorted(glob.glob(os.path.join(BASE,"*.drawio"))) + sorted(glob.glob(os.path.join(BASE,"*.svg")))
badp = []
for f in files:
    try: ET.parse(f)
    except Exception as e: badp.append((os.path.basename(f), e))
(ok if not badp else bad)(f"{len(files)} .drawio/.svg files parse as XML; failures = {len(badp)} {badp[:5]}")

# 4. each SVG's content attribute re-parses as an mxfile
badc = []
nsvg = 0
for f in sorted(glob.glob(os.path.join(BASE,"*.svg"))):
    root = ET.parse(f).getroot()
    c = root.get("content")
    if not c: badc.append((os.path.basename(f), "no content attr")); continue
    nsvg += 1
    try:
        r = ET.fromstring(c)
        if r.tag != "mxfile": badc.append((os.path.basename(f), "root=%s" % r.tag)); continue
        if r.find(".//mxGraphModel") is None: badc.append((os.path.basename(f), "no mxGraphModel"))
    except Exception as e: badc.append((os.path.basename(f), str(e)[:60]))
(ok if not badc else bad)(f"{nsvg} standalone SVGs have draw.io-editable mxfile content; failures = {len(badc)} {badc[:5]}")

# 5. same two checks for the SVGs INLINED in each HTML
for h in HTMLS:
    txt = open(os.path.join(BASE,h), encoding="utf-8").read()
    svgs = re.findall(r"<svg\b.*?</svg>", txt, re.S)
    p_ok = c_ok = 0; errs=[]
    for i,s in enumerate(svgs):
        try:
            r = ET.fromstring(s); p_ok += 1
        except Exception as e:
            errs.append((i,"svg parse: "+str(e)[:60])); continue
        c = r.get("content")
        if not c: errs.append((i,"no content")); continue
        try:
            m = ET.fromstring(c)
            if m.tag=="mxfile" and m.find(".//mxGraphModel") is not None: c_ok += 1
            else: errs.append((i,"content not mxfile"))
        except Exception as e: errs.append((i,"content parse: "+str(e)[:60]))
    msg = f"{h}: {len(svgs)} inlined <svg>, parse ok {p_ok}, mxfile content ok {c_ok}"
    (ok if (len(svgs)==p_ok==c_ok and svgs) else bad)(msg + (f" errs={errs[:5]}" if errs else ""))

# 6. every inlined <svg> is byte-identical to its standalone .svg (exact substring compare)
std = {}
for f in sorted(glob.glob(os.path.join(BASE,"*.svg"))):
    s = open(f, encoding="utf-8").read()
    std[os.path.basename(f)[:-4]] = re.search(r"<svg\b.*?</svg>", s, re.S).group(0)
for h in HTMLS:
    txt = open(os.path.join(BASE,h), encoding="utf-8").read()
    names = []
    for s in re.findall(r"<svg\b.*?</svg>", txt, re.S):
        m = [k for k,v in std.items() if v == s]
        names.append(m[0] if m else "NOT-IDENTICAL")
    n_bad = names.count("NOT-IDENTICAL")
    (ok if n_bad==0 else bad)(f"{h}: inlined SVGs byte-identical to standalone .svg -> {names}")

print()
print("RESULT:", "ALL CHECKS PASS" if not fails else f"{len(fails)} FAILURES")
sys.exit(1 if fails else 0)
