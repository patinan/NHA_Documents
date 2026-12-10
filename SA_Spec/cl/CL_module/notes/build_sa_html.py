#!/usr/bin/env python3
"""Build CL_module_SA.html (and, later, the user edition) from a template that
carries {{SVG_<name>}} placeholders, substituting each with the *contents* of
CL_module/<name>.svg.

Re-run this after every `python3 notes/gen_diagrams.py` — plan rule 6.

    python3 Spec/SA/cl/CL_module/notes/build_sa_html.py            # technical doc
    python3 Spec/SA/cl/CL_module/notes/build_sa_html.py user       # user doc (step 11)
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.dirname(HERE)

TARGETS = {
    "tech": ("CL_module_SA_template.html", "CL_module_SA.html"),
    "user": ("CL_module_SA_user_template.html", "CL_module_SA_user.html"),
}


def build(which):
    tpl_name, out_name = TARGETS[which]
    tpl_path = os.path.join(HERE, tpl_name)
    out_path = os.path.join(OUT_DIR, out_name)
    with open(tpl_path, encoding="utf-8") as fh:
        html = fh.read()

    used = []

    def sub(match):
        name = match.group(1)
        svg_path = os.path.join(OUT_DIR, name + ".svg")
        with open(svg_path, encoding="utf-8") as fh:
            svg = fh.read().strip()
        used.append(name)
        return svg

    html = re.sub(r"\{\{SVG_([A-Za-z0-9_]+)\}\}", sub, html)

    leftover = re.findall(r"\{\{SVG[^}]*\}\}", html)
    if leftover:
        raise SystemExit("unsubstituted placeholders: %s" % leftover)

    # marker ids must be unique inside the assembled page
    markers = re.findall(r'<marker id="([^"]+)"', html)
    dupes = {m for m in markers if markers.count(m) > 1}
    if dupes:
        raise SystemExit("duplicate marker ids in one page: %s" % sorted(dupes))

    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    print("wrote %s (%.1f KB, %d diagrams: %s)"
          % (out_path, len(html.encode("utf-8")) / 1024.0, len(used), ", ".join(used)))


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "tech")
