#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CL module SA — step 9 diagram generator.

ONE script for every diagram of the CL module SA doc set.
Based on `.claude/skills/nha-sa-module-doc/references/diagram_generator.py`
(node/edge list -> matching SVG + embedded draw.io mxfile), extended with:
  * per-edge stroke colour / width / dash pattern  (CL_cross_module needs five
    visually distinct edge types)
  * multi-line edge labels
  * a `note` node kind (left-aligned annotation box)
  * Thai-aware label width estimation
  * self-check: every .svg / .drawio re-parsed as XML, and the SVG `content`
    attribute re-parsed as an mxfile, right after writing.

Output: Spec/SA/cl/CL_module/<name>.svg + <name>.drawio
Run:    python3 Spec/SA/cl/CL_module/notes/gen_diagrams.py
"""
import html, os, xml.etree.ElementTree as ET

OUT = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/..")

STYLES = {
    "start":    ("#d5e8d4", "#82b366", "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"),
    "process":  ("#dae8fc", "#6c8ebf", "rounded=0;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"),
    "decision": ("#ffe6cc", "#d79b00", "rhombus;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;"),
    "io":       ("#fff2cc", "#d6b656", "shape=parallelogram;perimeter=parallelogramPerimeter;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"),
    "error":    ("#f8cecc", "#b85450", "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;"),
    "state":    ("#dae8fc", "#6c8ebf", "rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;"),
    "stateG":   ("#d5e8d4", "#82b366", "rounded=1;whiteSpace=wrap;html=1;fillColor=#d5e8d4;strokeColor=#82b366;"),
    "stateR":   ("#f8cecc", "#b85450", "rounded=1;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;"),
    "stateY":   ("#fff2cc", "#d6b656", "rounded=1;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;"),
    "group":    ("#f5f5f5", "#999999", "rounded=1;whiteSpace=wrap;html=1;fillColor=#f5f5f5;strokeColor=#999999;dashed=1;verticalAlign=top;fontStyle=1;"),
    "lane":     ("#fbfbfb", "#b3b3b3", "rounded=0;whiteSpace=wrap;html=1;fillColor=#fbfbfb;strokeColor=#b3b3b3;verticalAlign=top;align=left;fontStyle=1;"),
    "ext":      ("#e1d5e7", "#9673a6", "rounded=0;whiteSpace=wrap;html=1;fillColor=#e1d5e7;strokeColor=#9673a6;"),
    "batch":    ("#ffe6cc", "#d79b00", "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffe6cc;strokeColor=#d79b00;"),
    "note":     ("#fffbe6", "#d6b656", "rounded=0;whiteSpace=wrap;html=1;fillColor=#fffbe6;strokeColor=#d6b656;align=left;verticalAlign=top;spacing=6;"),
    "noteR":    ("#fdeceb", "#b85450", "rounded=0;whiteSpace=wrap;html=1;fillColor=#fdeceb;strokeColor=#b85450;align=left;verticalAlign=top;spacing=6;"),
    "table":    ("#ffffff", "#1f3a5f", "shape=table;startSize=26;container=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#1f3a5f;"),
}

# edge palettes used across diagrams
E_USER  = "#2e7d32"   # a user deliberately did this
E_SYS   = "#1f6fb2"   # another module / application code
E_BATCH = "#c77700"   # batch job
E_SAP   = "#7b52ab"   # SAP / external
E_BAD   = "#b85450"   # broken / error path
E_DEF   = "#444444"


def esc(s):
    return html.escape(s, quote=True)


def textw(s, fs):
    """rough pixel width of a label — Thai glyphs are far wider than latin"""
    w = 0.0
    for ch in s:
        w += fs * (0.95 if ord(ch) > 0x0E00 else 0.56)
    return w


class D:
    def __init__(self, name, width, height):
        self.name, self.w, self.h = name, width, height
        self.nodes, self.edges = {}, []

    def n(self, nid, kind, label, x, y, w=200, h=50, fs=13, sub=None):
        self.nodes[nid] = dict(kind=kind, label=label, x=x, y=y, w=w, h=h, fs=fs, sub=sub)

    def e(self, src, dst, label="", pts=None, dashed=False, lpos=None, exit=None, entry=None,
          color=E_DEF, width=1.5, dash=None, exit_off=0.0, entry_off=0.0):
        """exit_off / entry_off shift the anchor along its side (-0.45 .. +0.45),
        so several edges can meet the same box side without stacking arrowheads."""
        self.edges.append(dict(src=src, dst=dst, label=label, pts=pts or [], dashed=dashed,
                               lpos=lpos, exit=exit, entry=entry, color=color, width=width,
                               dash=dash, exit_off=exit_off, entry_off=entry_off))

    # ---------- geometry ----------
    @staticmethod
    def _side_pt(n, side, off=0.0):
        if side == "top":
            return (n["x"] + n["w"] * (0.5 + off), n["y"])
        if side == "bottom":
            return (n["x"] + n["w"] * (0.5 + off), n["y"] + n["h"])
        if side == "left":
            return (n["x"], n["y"] + n["h"] * (0.5 + off))
        return (n["x"] + n["w"], n["y"] + n["h"] * (0.5 + off))

    @staticmethod
    def _side_frac(side, off):
        if side == "top":
            return (0.5 + off, 0)
        if side == "bottom":
            return (0.5 + off, 1)
        if side == "left":
            return (0, 0.5 + off)
        return (1, 0.5 + off)

    def _anchor(self, a, b, exit=None, entry=None, exit_off=0.0, entry_off=0.0):
        ax, ay = a["x"] + a["w"] / 2, a["y"] + a["h"] / 2
        bx, by = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
        if not exit:
            if by > ay + a["h"]:
                exit = "bottom"
            elif by < ay - a["h"]:
                exit = "top"
            elif bx > ax:
                exit = "right"
            else:
                exit = "left"
        if not entry:
            if by > ay + a["h"]:
                entry = "top"
            elif by < ay - a["h"]:
                entry = "bottom"
            elif bx > ax:
                entry = "left"
            else:
                entry = "right"
        p1, p2 = self._side_pt(a, exit, exit_off), self._side_pt(b, entry, entry_off)
        if exit in ("top", "bottom") and entry in ("top", "bottom") and abs(p1[0] - p2[0]) <= 12:
            p1 = (p2[0], p1[1])
        if exit in ("left", "right") and entry in ("left", "right") and abs(p1[1] - p2[1]) <= 12:
            p1 = (p1[0], p2[1])
        return p1, p2, exit, entry

    def _path(self, e):
        a, b = self.nodes[e["src"]], self.nodes[e["dst"]]
        p1, p2, exit, entry = self._anchor(a, b, e.get("exit"), e.get("entry"),
                                           e.get("exit_off", 0.0), e.get("entry_off", 0.0))
        pts = [p1] + e["pts"] + [p2]
        d = "M%g,%g" % pts[0]
        prev = pts[0]
        n = len(pts)
        for i, p in enumerate(pts[1:], start=1):
            if abs(p[0] - prev[0]) > 1 and abs(p[1] - prev[1]) > 1:
                if i == n - 1:
                    horiz_first = entry in ("top", "bottom")
                elif i == 1:
                    horiz_first = exit in ("left", "right")
                else:
                    horiz_first = False
                if horiz_first:
                    d += " L%g,%g" % (p[0], prev[1])
                else:
                    d += " L%g,%g" % (prev[0], p[1])
            d += " L%g,%g" % p
            prev = p
        return d, pts

    # ---------- SVG ----------
    def _svg_node(self, nid, n):
        f, s, _ = STYLES[n["kind"]]
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        cx, cy = x + w / 2, y + h / 2
        out = []
        if n["kind"] in ("start",):
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{f}" stroke="{s}"/>')
        elif n["kind"] in ("error", "state", "stateG", "stateR", "stateY", "group", "lane"):
            dash = ' stroke-dasharray="6 4"' if n["kind"] in ("group",) else ""
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{f}" stroke="{s}"{dash}/>')
        elif n["kind"] == "decision":
            out.append(f'<polygon points="{cx},{y} {x+w},{cy} {cx},{y+h} {x},{cy}" fill="{f}" stroke="{s}"/>')
        elif n["kind"] == "io":
            k = 15
            out.append(f'<polygon points="{x+k},{y} {x+w},{y} {x+w-k},{y+h} {x},{y+h}" fill="{f}" stroke="{s}"/>')
        elif n["kind"] == "table":
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{s}"/>')
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="26" fill="#1f3a5f" stroke="{s}"/>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{s}"/>')
        lines = n["label"].split("\n")
        fs = n["fs"]
        if n["kind"] == "table":
            out.append(f'<text x="{cx}" y="{y+13}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" font-weight="bold" fill="#ffffff">{esc(lines[0])}</text>')
            ty = y + 26 + 10
            for row in (n["sub"] or []):
                out.append(f'<text x="{x+8}" y="{ty}" dominant-baseline="central" font-size="{fs-2}" fill="#1f2d3d">{esc(row)}</text>')
                ty += 15
        elif n["kind"] in ("note", "noteR"):
            ty = y + 15
            for i, ln in enumerate(lines):
                weight = ' font-weight="bold"' if i == 0 and ln.endswith(":") else ""
                out.append(f'<text x="{x+9}" y="{ty}" dominant-baseline="central" font-size="{fs}"{weight} fill="#1f2d3d">{esc(ln)}</text>')
                ty += fs + 5
        elif n["kind"] in ("group", "lane"):
            out.append(f'<text x="{x+10}" y="{y+17}" font-size="{fs}" font-weight="bold" fill="#555555">{esc(lines[0])}</text>')
            ty = y + 17 + fs + 4
            for ln in lines[1:]:
                out.append(f'<text x="{x+10}" y="{ty}" font-size="{fs-1}" fill="#777777">{esc(ln)}</text>')
                ty += fs + 3
        else:
            n_l = len(lines)
            start_y = cy - (n_l - 1) * (fs + 3) / 2
            for i, ln in enumerate(lines):
                weight = ' font-weight="bold"' if i == 0 and n_l > 1 else ""
                out.append(f'<text x="{cx}" y="{start_y + i*(fs+3)}" text-anchor="middle" dominant-baseline="central" font-size="{fs}"{weight} fill="#1f2d3d">{esc(ln)}</text>')
        return "\n".join(out)

    def _svg_edge(self, e, marker_prefix):
        d, pts = self._path(e)
        col = e["color"]
        dash = e["dash"] or ("5 4" if e["dashed"] else None)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        marker = f'{marker_prefix}_{col.lstrip("#")}'
        out = [f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{e["width"]}" marker-end="url(#{marker})"{da}/>']
        if e["label"]:
            if e.get("lpos"):
                mx, my = e["lpos"]
            elif e["pts"]:
                mx, my = e["pts"][0]
            else:
                mx, my = (pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2
            lines = e["label"].split("\n")
            fs = 11
            tw = max(max(textw(l, fs) for l in lines) + 10, 24)
            th = len(lines) * (fs + 3) + 4
            out.append(f'<rect x="{mx - tw/2}" y="{my - th/2}" width="{tw}" height="{th}" rx="3" fill="#ffffff" opacity="0.92" stroke="{col}" stroke-opacity="0.35"/>')
            ty = my - (len(lines) - 1) * (fs + 3) / 2
            for ln in lines:
                out.append(f'<text x="{mx}" y="{ty}" text-anchor="middle" dominant-baseline="central" font-size="{fs}" fill="{col}">{esc(ln)}</text>')
                ty += fs + 3
        return "\n".join(out)

    # ---------- mxfile ----------
    def mxfile(self):
        cells = []
        for nid, n in self.nodes.items():
            _, _, style = STYLES[n["kind"]]
            label = n["label"].replace("\n", "&#10;")
            if n["kind"] == "table" and n["sub"]:
                label = n["label"] + "&#10;" + "&#10;".join(n["sub"])
                style = "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#1f3a5f;verticalAlign=top;fontStyle=1;align=left;spacing=6;"
            cells.append(
                f'<mxCell id="{nid}" value="{esc(label)}" style="{esc(style)}" vertex="1" parent="1">'
                f'<mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" as="geometry"/></mxCell>')
        for i, e in enumerate(self.edges):
            _, _, exit, entry = self._anchor(self.nodes[e["src"]], self.nodes[e["dst"]],
                                             e.get("exit"), e.get("entry"),
                                             e.get("exit_off", 0.0), e.get("entry_off", 0.0))
            ex, ey = self._side_frac(exit, e.get("exit_off", 0.0))
            nx, ny = self._side_frac(entry, e.get("entry_off", 0.0))
            style = ("edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=classic;"
                     f"exitX={ex};exitY={ey};exitDx=0;exitDy=0;entryX={nx};entryY={ny};entryDx=0;entryDy=0;"
                     f"strokeColor={e['color']};strokeWidth={e['width']};")
            dash = e["dash"] or ("5 4" if e["dashed"] else None)
            if dash:
                style += "dashed=1;dashPattern=" + dash.replace(" ", " ") + ";"
            geo = '<mxGeometry relative="1" as="geometry"/>'
            if e["pts"]:
                pts = "".join(f'<mxPoint x="{p[0]}" y="{p[1]}"/>' for p in e["pts"])
                geo = f'<mxGeometry relative="1" as="geometry"><Array as="points">{pts}</Array></mxGeometry>'
            val = e["label"].replace("\n", "&#10;")
            cells.append(
                f'<mxCell id="e{i}" value="{esc(val)}" style="{esc(style)}" edge="1" parent="1" '
                f'source="{e["src"]}" target="{e["dst"]}">{geo}</mxCell>')
        return (
            f'<mxfile host="app.diagrams.net" type="device"><diagram name="{esc(self.name)}" id="d1">'
            f'<mxGraphModel dx="800" dy="600" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
            f'arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.w}" pageHeight="{self.h}" math="0" shadow="0">'
            f'<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) +
            '</root></mxGraphModel></diagram></mxfile>')

    def write(self, basename, marker):
        mx = self.mxfile()
        content = mx.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        colors = sorted({e["color"] for e in self.edges})
        defs = "".join(
            f'<marker id="{marker}_{c.lstrip("#")}" markerWidth="10" markerHeight="10" refX="8" refY="3" '
            f'orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" fill="{c}"/></marker>'
            for c in colors)
        parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
            f'style="background:#ffffff;font-family:\'Sarabun\',\'Tahoma\',\'Segoe UI\',sans-serif" '
            f'content="{content}">',
            f'<defs>{defs}</defs>',
            f'<rect x="0" y="0" width="{self.w}" height="{self.h}" fill="#ffffff"/>',
        ]
        for nid, n in self.nodes.items():
            if n["kind"] in ("group", "lane"):
                parts.append(self._svg_node(nid, n))
        for e in self.edges:
            parts.append(self._svg_edge(e, marker))
        for nid, n in self.nodes.items():
            if n["kind"] not in ("group", "lane"):
                parts.append(self._svg_node(nid, n))
        parts.append("</svg>")
        svg = "\n".join(parts)
        svg_path, dio_path = f"{OUT}/{basename}.svg", f"{OUT}/{basename}.drawio"
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg)
        with open(dio_path, "w", encoding="utf-8") as f:
            f.write(mx)
        # ---- self-check (step 12 pulled forward) ----
        root = ET.parse(svg_path).getroot()
        ET.parse(dio_path)
        ET.fromstring(root.get("content"))
        print(f"{basename:26s} {self.w}x{self.h}  {len(self.nodes):3d} nodes {len(self.edges):3d} edges")


# =====================================================================
# 1. CL_state_stock_status — the module's ONLY justified state diagram
#    (notes/08_synthesis.md §5.2; nodes code-first, actor on every edge,
#     DELETE_FLAG drawn as a separate lane, not a state)
# =====================================================================
def state_stock_status():
    d = D("CL_state_stock_status", 1660, 950)

    # legend = actors (edge colour tells who moves the status)
    d.n("a_user", "stateG", "ผู้ใช้ CL5I030 แก้ไขสถานะบ้าน (เช่าเหมา)\nเส้นสีเขียว = ผู้ใช้สั่งเอง",
        40, 40, 380, 76, fs=13)
    d.n("a_mod", "state", "โมดูลอื่น: CT (21 จุด) · RE (5) · PC · OD · IN · DM\nเส้นสีน้ำเงิน = โปรแกรมอื่นเขียนทับ",
        520, 40, 520, 76, fs=13)
    d.n("a_batch", "batch", "Batch 10 คลาส (B-1…B-12)\nเส้นสีส้ม = งานกลางคืนเขียนทับ",
        1160, 40, 460, 76, fs=13)

    # states
    d.n("birth", "start", "แถวใหม่ใน CL_STOCK_ITEM\nCL1I020 + SAP", 40, 350, 230, 84, fs=13)
    d.n("s0", "stateG", "0\nว่าง", 460, 350, 200, 84, fs=17)
    d.n("s1", "state", "1\nจอง/เช่า", 900, 350, 200, 84, fs=17)
    d.n("s2", "stateR", "2\nตัดสต๊อค", 1340, 350, 200, 84, fs=17)
    d.n("s3", "stateY", "3\nซ่อมปรับปรุง", 460, 670, 200, 84, fs=17)

    # DELETE_FLAG lane — orthogonal to the status, not a state
    d.n("lane_df", "lane", "เส้นทางแยก: CL_STOCK_ITEM.DELETE_FLAG (ไม่ใช่สถานะ)",
        1100, 500, 520, 230, fs=13)
    d.n("df", "stateR", "DELETE_FLAG = 'Y'\nCL5I040 ปรับลดหน่วย", 1130, 570, 220, 74, fs=13)
    d.n("df_note", "note",
        "• ตั้งโดย CL5I040, cascade CL5I010, SAP MM\n"
        "• ไม่มีผู้เขียน STOCK_STATUS รายใดตรวจ flag นี้\n"
        "• แถวยังคงสถานะเดิม → เกิดคู่ซ้ำ (twins)\n"
        "• ไม่บันทึก USER_ID ว่าใครเป็นผู้ยกเลิก",
        1370, 560, 230, 100, fs=10.5)

    # birth
    d.e("birth", "s0", "สร้างแถวจาก SAP", color=E_SAP, width=1.8)

    # green — the only deliberate user transitions
    d.e("s0", "s1", "CL5I030 (ผู้ใช้) 0 → 1\nSAP goods movement 344",
        pts=[(600, 275), (960, 275)], exit="top", entry="top", exit_off=0.2, entry_off=-0.2,
        lpos=(780, 275), color=E_USER, width=2.0)
    d.e("s1", "s0", "CL5I030 (ผู้ใช้) 1 → 0\nSAP goods movement 343",
        pts=[(960, 505), (600, 505)], exit="bottom", entry="bottom", exit_off=-0.2, entry_off=0.2,
        lpos=(780, 505), color=E_USER, width=2.0)

    # blue — other modules
    d.e("s0", "s1", "CT·RE·PC·OD·IN·DM → 1", exit="right", entry="left", color=E_SYS)
    d.e("s1", "s2", "CT → 2 (CT3I310)", exit="right", entry="left", color=E_SYS)

    # orange — batch
    d.e("s1", "s2", "Batch B-1 บันทึกขาย · B-10/B-11 TA-Bank → 2",
        pts=[(1050, 300), (1390, 300)], exit="top", entry="top", exit_off=0.25, entry_off=-0.25,
        lpos=(1220, 300), color=E_BATCH, width=1.8)
    d.e("s2", "s0", "Batch → 0 : B-2/3/4 ยกเลิก · B-6/B-7 ปิดสัญญา · B-8/B-9 ปลดอายัด\n"
                    "มีเพียง B-6 (ProcessCloseContractUtils:611) ที่ตรวจเงื่อนไข",
        pts=[(1510, 230), (630, 230)], exit="top", entry="top", exit_off=0.35, entry_off=0.35,
        lpos=(1070, 230), color=E_BATCH, width=1.8)

    # red dashed — intended rollback that does not work
    d.e("s2", "s1", "ตั้งใจคืนสต๊อก 2 → 1 แต่ใช้งานไม่ได้\n"
                    "B-10 คำสั่ง update ถูก comment · B-11 ส่ง contractId แทน materialNo",
        pts=[(1390, 480), (1160, 480)], exit="bottom", entry="right", exit_off=-0.25, entry_off=0.4,
        lpos=(1275, 480), color=E_BAD, width=1.8, dashed=True)

    # 0 <-> 3 : no CL screen
    d.e("s0", "s3", "0 ↔ 3 : PC และ batch เท่านั้น (ไม่มีหน้าจอ CL)\nบันทึกไว้ใน CL_STOCK_ITEM_CHANGE",
        exit="bottom", entry="top", lpos=(560, 562), color=E_SYS, dashed=True)

    d.n("n_birth", "note",
        "การเกิดของแถว (CL1I020 → SAP YMM008 + YMM002):\n"
        "• BapiUtils.getStatusHouse:440-484 กำหนดค่า 0 / 1 / 2 / 3\n"
        "  จากยอด UR / QI / BL ของ SAP\n"
        "• ไม่เข้าเงื่อนไขใดเลย → 0 ว่าง (fail-open, ไม่มี else)\n"
        "• ถ้า SAP ล่ม แถวไม่ถูกสร้างเลย แต่ระบบแจ้งบันทึกสำเร็จ",
        40, 490, 380, 130, fs=11)

    d.n("n_find", "noteR",
        "ข้อค้นพบที่ต้องยืนยันกับผู้ใช้:\n"
        "• CL5I030 ทำได้เพียง 2 จาก 12 เส้นทางที่เป็นไปได้ — การเปลี่ยนสถานะที่เหลือเกิดขึ้นโดยไม่มีผู้ใช้สั่ง\n"
        "• งาน batch 10 คลาสเขียนคอลัมน์นี้ และไม่มีตารางเวลาการรันอยู่ในซอร์สโค้ด (OQ-F1)\n"
        "  → การแก้ไขด้วย CL5I030 ถูกทับเมื่อใดก็ได้ และไม่มีร่องรอยว่าใครแก้ (ไม่เขียน USER_ID / LAST_DATE)\n"
        "• เมื่อ SAP goods movement ล้มเหลว แถวใน Oracle เปลี่ยนไปแล้ว — ไม่มี transaction ร่วมกัน",
        40, 780, 1010, 140, fs=11.5)

    d.n("n_word", "note",
        "คำเรียกสถานะ (ยึดตาม comment ของ schema):\n"
        "0 ว่าง · 1 จอง/เช่า · 2 ตัดสต๊อค · 3 ซ่อมปรับปรุง\n"
        "หน้าจอ CL5I040 ใช้คำต่างออกไป: 0 = ว่างพร้อมขาย,\n"
        "1 = ไม่ว่าง, 3 = ว่างไม่พร้อมขาย\n"
        "CL5I030 ปฏิเสธการเปลี่ยน 0 ↔ 2 ด้วยข้อความ\n"
        "'ไม่จัดทำโปรแกรม  ไปเพิ่มงานในการตรวจสอบกับ SAP\n"
        " ก่อนการแก้ไขสถานะบ้าน'",
        1080, 780, 540, 140, fs=11)

    return d, "CL_state_stock_status", "arrowState"




# =====================================================================
# 2. CL_module_overview — the five stages (notes/08 §1.1) + the batch gate
# =====================================================================
def module_overview():
    d = D("CL_module_overview", 1700, 1010)

    stages = [
        ("st1", 40, "ขั้นที่ 1  ตั้งค่าระบบและข้อมูลอ้างอิง",
         "CL1I080 กำหนดค่าเริ่มต้นระบบ\nCL0I010 ที่อยู่ กคช. · CL0I020 จังหวัด/อำเภอ\nCL0I040 คำนำหน้าชื่อ · CL0I050 Business Unit\nCL1I010 รหัส สช. · CL1I090 หน่วยงาน\nCL1I070 วันหยุด"),
        ("st2", 372, "ขั้นที่ 2  เปิดโครงการและสร้าง stock",
         "CL1I020 ข้อมูลโครงการ\n(+_1 รายละเอียด, _1_1 แบบบ้าน, _1_2 ทำเล)\nCL1I021 โครงการรับผิดชอบ ฝ่าย บข.\nCL1I022 ยกเลิก/ปรับลดหน่วย\nCL5I010 แก้ไขแบบบ้าน · CL5I020 แก้ไขทำเล"),
        ("st3", 704, "ขั้นที่ 3  ธนาคารและช่องทางรับชำระ",
         "CL1I050 ข้อมูลธนาคาร (ดึงจาก SAP)\nCL1I051 บัญชีธนาคาร การเคหะ\nCL2I010 ช่องรับชำระที่ counter\n(CL1I060 สาขาธนาคาร — ตารางไม่มีจริง)"),
        ("st4", 1036, "ขั้นที่ 4  งานที่กระทบข้อมูลจริง",
         "CL5I030 แก้ไขสถานะบ้าน (เช่าเหมา)\nCL5I040 ปรับลดหน่วย (ยกเลิก Stock)\nCL4I010 สร้างรหัสลูกค้าในสัญญา\nCL3I010 แจ้งเตือนผู้ใช้ (+_1, _2)"),
        ("st5", 1368, "ขั้นที่ 5  รายงาน",
         "CL1R010 ตรวจนับสินค้าประจำปี\nCL1R021 โครงการรับผิดชอบ ฝ่าย บข.\nCL1R022 โครงการยกเลิก/ปรับลดหน่วย\nCL1R051 บัญชีธนาคาร การเคหะ"),
    ]
    for nid, x, title, body in stages:
        d.n(nid, "process", title + "\n" + body, x, 60, 292, 168, fs=11.5)

    data = [
        ("d1", 40, "INITIAL_PROGRAM_CONFIG · CL_LOCATION\nCL_TITLE · CL_BUSINESS_AREA/PLACE · CL_HOLIDAY"),
        ("d2", 372, "CL_PROJECT · CL_MODEL · CL_SUB_MODEL\nCL_STOCK_ITEM (สร้างจาก SAP) · CL_CANCEL_PROJ"),
        ("d3", 704, "CL_BANK · CL_ACCOUNT · PM_MAPPING_BANK\nCL_COUNTER_PAYMENT_CHANNEL"),
        ("d4", 1036, "CL_STOCK_ITEM.STOCK_STATUS / DELETE_FLAG\nCT_CONTRACT.CUST_CODE · CL_ALERT_MESSAGE"),
        ("d5", 1368, "ไฟล์ .rpt บน Crystal report server\n(ไม่มี SQL อยู่ในซอร์สโค้ด)"),
    ]
    for nid, x, body in data:
        d.n(nid, "io", body, x, 280, 292, 70, fs=11)

    for a, b in [("st1", "st2"), ("st2", "st3"), ("st3", "st4"), ("st4", "st5")]:
        d.e(a, b, "", exit="right", entry="left", color="#999999")
    for i in range(1, 6):
        d.e(f"st{i}", f"d{i}", "", exit="bottom", entry="top", color="#999999")

    d.n("cons", "state",
        "โมดูลที่ใช้ข้อมูลของ CL\n"
        "CT ทำสัญญา (1,429 การอ้างอิง) · RE จอง (465) · PM รับชำระ (329) · DM (266) · PC ราคา/เช่า (231) · OD · IN · RD · NP\n"
        "และ LOV ของทั้งระบบ 120 จาก 288 รายการ อ่านตาราง CL",
        40, 420, 1288, 96, fs=12)
    d.n("sap", "ext",
        "SAP (ผ่าน BAPI)\nYMM008 / YMM002 รายการบ้าน\nZAP_I_004 ข้อมูลธนาคาร\nZAR_I_001/002/003 ลูกค้า\nGOODSMVT 343/344",
        1368, 420, 292, 150, fs=11.5)

    d.e("d3", "cons", "ทุกโมดูลอ่านข้อมูลชุดนี้", exit="bottom", entry="top", color=E_SYS, width=1.8,
        lpos=(850, 398))
    d.e("d2", "sap", "ขั้น 2: YMM008 / YMM002 ดึงรายการบ้าน",
        pts=[(634, 372), (1440, 372)], exit="bottom", entry="top", exit_off=0.4, entry_off=-0.25,
        lpos=(760, 372), color=E_SAP, dashed=True)
    d.e("d4", "sap", "ขั้น 4: GOODSMVT 343/344 · ZAR_I_001/002/003",
        pts=[(1298, 396), (1520, 396)], exit="bottom", entry="top", exit_off=0.4, entry_off=0.3,
        lpos=(1150, 396), color=E_SAP, dashed=True)

    # batch band + the CL_AUTO_PROCESS_LOG gate
    d.n("batch", "batch",
        "งาน Batch (nha.process.*) 49 คลาส\n10 คลาสเขียน CL_STOCK_ITEM.STOCK_STATUS ทับ",
        40, 640, 380, 84, fs=12)
    d.n("log", "io", "CL_AUTO_PROCESS_LOG\nตาราง CL ที่มีแต่ batch ใช้ (ไม่มีหน้าจอ)", 500, 640, 320, 84, fs=11.5)
    d.n("gate", "decision", "มีแถว process_name='autoFine'\nในช่วงวันที่กำหนดหรือไม่", 880, 630, 320, 104, fs=11.5)
    d.n("jobs", "batch", "6 งาน บอกเลิกสัญญา / เพิกถอน\nAutoProcessCancelDM ฯลฯ", 1280, 640, 380, 84, fs=12)
    d.n("stop", "error", "จบงานเงียบ ๆ — ไม่มี exception\nไม่มีข้อความ ไม่มี log", 880, 790, 320, 74, fs=11.5)

    d.e("batch", "log", "เขียน log ทุกครั้ง", color=E_BATCH)
    d.e("log", "gate", "", color=E_BATCH)
    d.e("gate", "jobs", "มี → ทำงานต่อ", color=E_BATCH)
    d.e("gate", "stop", "ไม่มี → หยุด", color=E_BAD)
    d.e("batch", "d4", "เขียนทับสถานะบ้านที่ผู้ใช้เพิ่งแก้", exit="top", entry="right",
        pts=[(230, 596), (1348, 596)], lpos=(720, 596), color=E_BAD, width=1.8, dashed=True)

    d.n("n_gate", "noteR",
        "จุดเดียวที่โมดูล CL ควบคุมการทำงานของระบบอื่น: ถ้า CL_AUTO_PROCESS_LOG ถูกล้างหรือย้ายมาแบบไม่มีข้อมูล\n"
        "งานบอกเลิก/เพิกถอน 6 งานจะไม่ทำงานโดยไม่มีข้อความแจ้งใด ๆ (ProcessCancelDMUtils.isAutoFineRunning:6739)\n"
        "และในซอร์สโค้ดทั้งระบบไม่มีตารางเวลาการรัน batch อยู่เลย — ต้องขอจากทีม IT (OQ-F1)",
        40, 890, 1620, 96, fs=12)

    return d, "CL_module_overview", "arrowOv"


# =====================================================================
# 3. CL_activity_diagram — swimlanes (notes/08 §1.2)
# =====================================================================
def activity_diagram():
    d = D("CL_activity_diagram", 1700, 1080)
    lanes = [("ln1", "ผู้ดูแลระบบ", 60, 150),
             ("ln2", "เจ้าหน้าที่ สช. / ฝ่ายขาย", 230, 150),
             ("ln3", "ระบบ FE (โปรแกรมเดิม)", 400, 250),
             ("ln4", "SAP", 670, 140),
             ("ln5", "งาน Batch (กลางคืน)", 830, 150)]
    for nid, title, y, h in lanes:
        d.n(nid, "lane", title, 40, y, 1620, h, fs=13)

    C = {1: 90, 2: 400, 3: 710, 4: 1020, 5: 1330}
    W = 280

    d.n("a1", "process", "CL1I080 กำหนด PostingDate\nและข้อมูลอ้างอิงพื้นฐาน", C[1], 90, W, 64, fs=11.5)
    d.n("a2", "process", "CL2I010 ลงทะเบียนช่องรับชำระ\nของเครื่อง counter", C[3], 90, W, 64, fs=11.5)
    d.n("a3", "process", "CL3I010 ประกาศข้อความ\nแจ้งเตือนผู้ใช้", C[5], 90, W, 64, fs=11.5)

    d.n("b1", "process", "CL1I020 บันทึกโครงการ\nและกดบันทึก", C[1], 260, W, 64, fs=11.5)
    d.n("b2", "process", "CL5I030 แก้ไขสถานะบ้าน\nCL5I040 ปรับลดหน่วย", C[3], 260, W, 64, fs=11.5)
    d.n("b3", "process", "CL4I010 สร้างรหัสลูกค้า\nในสัญญา (เป็นชุด)", C[4], 260, W, 64, fs=11.5)

    d.n("c1", "io", "สร้าง CL_PROJECT\nCL_MODEL / CL_SUB_MODEL", C[1], 430, W, 64, fs=11)
    d.n("c2", "io", "สร้าง CL_STOCK_ITEM\n1 แถวต่อ 1 material", C[2], 430, W, 64, fs=11)
    d.n("c3", "io", "UPDATE STOCK_STATUS / DELETE_FLAG\n(ไม่บันทึก USER_ID)", C[3], 430, W, 64, fs=11)
    d.n("c4", "io", "UPDATE CT_CONTRACT.CUST_CODE\n(ตารางของโมดูล CT)", C[4], 430, W, 64, fs=11)
    d.n("c5", "io", "alertmessage.jsp แสดง popup\nบนทุกหน้าจอของทุกโมดูล", C[5], 430, W, 64, fs=11)
    d.n("cerr", "error", "SAP ล่ม: exception ถูกกลืน\nโครงการถูกบันทึกโดยไม่มีบ้านสักหลัง", 250, 540, 300, 64, fs=11)
    d.n("cerr2", "error", "SAP ล้มเหลว: Oracle เปลี่ยนไปแล้ว\nไม่มี transaction ร่วม", 830, 540, 290, 64, fs=11)

    d.n("e1", "batch", "batch 10 คลาส เขียน STOCK_STATUS ทับ\nโดยไม่ตรวจ DELETE_FLAG", C[3], 860, W, 64, fs=11)
    d.n("e2", "io", "เขียน CL_AUTO_PROCESS_LOG\nซึ่งเป็นเงื่อนไขเปิดงานอีก 6 งาน", C[1], 860, W, 64, fs=11)

    d.n("d1", "ext", "YMM008 + YMM002\nรายการ material ของโครงการ", C[2], 700, W, 64, fs=11)
    d.n("d2", "ext", "BAPI_GOODSMVT_CREATE\nmove type 343 / 344", C[3], 700, W, 64, fs=11)
    d.n("d3", "ext", "ZAR_I_001 / 002 / 003\nสร้าง-แก้ไขลูกค้าใน SAP", C[4], 700, W, 64, fs=11)

    d.e("a1", "b1", "ต้องตั้งค่าให้เสร็จก่อน", exit="bottom", entry="top", color=E_SYS)
    d.e("b1", "c1", "", exit="bottom", entry="top", color=E_USER)
    d.e("c1", "c2", "", exit="right", entry="left", color=E_SYS)
    d.e("c2", "d1", "เรียก SAP ระหว่างบันทึก", exit="bottom", entry="top", color=E_SAP,
        exit_off=0.4, entry_off=0.4, lpos=(660, 600))
    d.e("d1", "c2", "คืนรายการบ้าน + สถานะ", exit="top", entry="bottom", color=E_SAP,
        exit_off=0.15, entry_off=0.15, dashed=True, lpos=(545, 646))
    d.e("c2", "cerr", "", exit="bottom", entry="top", color=E_BAD, exit_off=-0.45, entry_off=0.4)
    d.e("b2", "c3", "", exit="bottom", entry="top", color=E_USER)
    d.e("c3", "d2", "ส่งตัดสต๊อก/คืนสต๊อกไป SAP", exit="bottom", entry="top", color=E_SAP,
        exit_off=-0.3, entry_off=-0.3, lpos=(840, 646))
    d.e("c3", "cerr2", "", exit="bottom", entry="top", color=E_BAD, exit_off=0.45, entry_off=-0.35)
    d.e("a2", "c3", "PM จะเปิดโปรแกรมรับชำระได้\nต่อเมื่อมีแถวของเครื่องนี้", exit="left", entry="top",
        pts=[(560, 122), (560, 410)], lpos=(560, 300), color=E_SYS, dashed=True, entry_off=-0.45)
    d.e("b3", "c4", "", exit="bottom", entry="top", color=E_USER)
    d.e("c4", "d3", "", exit="bottom", entry="top", color=E_SAP)
    d.e("a3", "c5", "", exit="bottom", entry="top", color=E_USER)
    d.e("e1", "c3", "เขียนทับสิ่งที่ผู้ใช้เพิ่งแก้", exit="right", entry="bottom", color=E_BAD,
        pts=[(1005, 892), (1005, 520)], lpos=(1210, 622), entry_off=0.45, width=1.8, dashed=True)
    d.e("e2", "e1", "gate: ถ้าไม่มีแถว autoFine\n6 งานจะไม่ทำงาน", exit="right", entry="left",
        color=E_BATCH, lpos=(560, 892))

    d.n("n_act", "note",
        "อ่านแผนภาพนี้อย่างไร: ลูกศรสีเขียว = ผู้ใช้สั่งเอง · สีน้ำเงิน = เงื่อนไขที่ระบบบังคับ · สีม่วง = การคุยกับ SAP · "
        "สีส้ม = งาน batch · สีแดงประ = เส้นทางที่ทำให้ข้อมูลเพี้ยนโดยผู้ใช้ไม่รู้ตัว",
        40, 1000, 1620, 60, fs=12)
    return d, "CL_activity_diagram", "arrowAct"


# =====================================================================
# 4. CL_flow_project — CL1I020_1 save (notes/03 §0.5, §2.2)
# =====================================================================
def flow_project():
    d = D("CL_flow_project", 1420, 1250)
    X, W = 330, 420          # main column
    XD, WD = 380, 320        # decisions
    XE, WE = 880, 440        # error / consequence column

    d.n("p1", "start", "ผู้ใช้กดบันทึกบนหน้าจอ CL1I020_1 (ข้อมูลโครงการ)", X, 40, W, 56, fs=12.5)
    d.n("p2", "decision", "เปิดจากการคลิกแถวในตาราง\n(โหมดแก้ไข) หรือไม่", XD, 126, WD, 92, fs=12)
    d.n("p2e", "process", "saveFlag = E : ใช้ PROJ_ID และ LAST_DATE\nของแถวที่คลิก แล้วเทียบ LAST_DATE ก่อนเขียน", XE, 130, WE, 60, fs=11.5)
    d.n("p2x", "error", "LAST_DATE ไม่ตรง → RowWasUpdatedException\n'key มีการ update ไปก่อนหน้านี้แล้ว' (หยุดทันที)", XE, 226, WE, 60, fs=11.5)

    d.n("p3", "process", "โหมดเพิ่ม: ตรวจรหัสโครงการซ้ำ\nselect count(*) from cl_project where proj_code='…'", X, 256, W, 64, fs=11.5)
    d.n("p4", "decision", "มีรหัสโครงการนี้แล้ว?", XD, 352, WD, 88, fs=12)
    d.n("p4x", "error", "แจ้ง 'รหัสโครงการนี้มีอยู่แล้ว' แล้วหยุด", XE, 360, WE, 56, fs=12)

    d.n("p5", "process", "saveFlag = I ; กำหนด INTERFACE_STATUS\n= PROJ_ID ของโครงการแม่ (กรณีแตก phrase)\nหรือ PROJ_CODE ของตัวเอง", X, 472, W, 74, fs=11.5)
    d.n("p6", "ext", "เรียก SAP : BAPI YMM008\nขอรายการ material ทั้งหมดของโครงการ", X, 580, W, 62, fs=12)
    d.n("p7", "decision", "SAP ตอบกลับสำเร็จหรือไม่", XD, 676, WD, 92, fs=12)
    d.n("p7x", "error", "catch (CallSapException) { }  ว่างเปล่า\nไม่มีข้อความ ไม่มี log ให้ผู้ใช้เห็น", XE, 668, WE, 60, fs=11.5)
    d.n("p7y", "error", "dataSapPj = null → รายการบ้านว่างเปล่า\nโครงการถูกบันทึกโดยไม่มีแถว CL_STOCK_ITEM เลย\nRE จองไม่ได้ · CT ทำสัญญาไม่ได้ · PC ตั้งราคาไม่ได้", XE, 764, WE, 74, fs=11.5)

    d.n("p8", "process", "ต่อ 1 material: เรียก SAP YMM002\nกำหนด MODEL_CODE / SUB_MODEL_CODE / HOUSE_NO จากรหัส material\nและ STOCK_STATUS จาก getStatusHouse (ไม่เข้าเงื่อนไข → 0)", X, 802, W, 78, fs=11.5)
    d.n("p9", "process", "cl1I020SaveTbClProject (transaction เดียว)\nCL_PROJECT → CL_MODEL → CL_SUB_MODEL → CL_STOCK_ITEM", X, 916, W, 68, fs=11.5)
    d.n("p10", "start", "สำเร็จ → กลับหน้าค้นหา (ข้อความรหัส 00001)", X, 1020, W, 56, fs=12.5)

    d.e("p1", "p2", "", color=E_SYS)
    d.e("p2", "p2e", "ใช่", exit="right", entry="left", color=E_SYS)
    d.e("p2e", "p2x", "ถ้าไม่ตรง", color=E_BAD)
    d.e("p2", "p3", "ไม่ใช่ (เพิ่มใหม่)", color=E_SYS)
    d.e("p3", "p4", "", color=E_SYS)
    d.e("p4", "p4x", "ซ้ำ", exit="right", entry="left", color=E_BAD)
    d.e("p4", "p5", "ไม่ซ้ำ", color=E_SYS)
    d.e("p2e", "p5", "ผ่านการตรวจ LAST_DATE", exit="bottom", entry="right", exit_off=0.4,
        pts=[(1370, 440), (860, 440)], lpos=(1010, 440), color=E_SYS, dashed=True)
    d.e("p5", "p6", "", color=E_SYS)
    d.e("p6", "p7", "", color=E_SYS)
    d.e("p7", "p7x", "ล้มเหลว", exit="right", entry="left", color=E_BAD)
    d.e("p7x", "p7y", "", color=E_BAD)
    d.e("p7", "p8", "สำเร็จ", color=E_SYS)
    d.e("p7y", "p9", "โครงการยังถูกบันทึก", exit="bottom", entry="right", pts=[(1100, 950)],
        lpos=(1010, 950), color=E_BAD, dashed=True)
    d.e("p8", "p9", "", color=E_SYS)
    d.e("p9", "p10", "", color=E_SYS)

    d.n("n1", "note",
        "จุดที่ต้องยืนยันกับผู้ใช้:\n"
        "• หน้าจอย่อย CL1I020_1_1 (แบบบ้าน) และ _1_2 (ทำเล) ไม่เขียนฐานข้อมูลเอง\n"
        "  เพียงเพิ่ม/แทนที่แถวในตารางบนฟอร์ม แล้วให้การบันทึกของ CL1I020_1 เขียนให้\n"
        "• ปุ่ม 'บันทึกทำเลจาก SAP' insert ทีละแถวโดยมี catch ว่างต่อแถว — แถวที่ผิดพลาดหายเงียบ\n"
        "• การลบโครงการเป็นการลบจริง (physical) แบบ cascade: CL_MODEL + CL_SUB_MODEL +\n"
        "  CL_STOCK_ITEM + CL_PROJECT โดยตรวจแค่ RE_CUST_BOOK และ CT_CONTRACT เท่านั้น",
        330, 1100, 990, 120, fs=11.5)
    d.n("n2", "noteR",
        "ข้อความที่ผู้ใช้เห็นระหว่างทาง (verbatim):\n"
        "• รหัสโครงการนี้มีอยู่แล้ว\n"
        "• กรุณาระบุรหัสโครงการ / กรุณาระบุโครงการ\n"
        "• กรุณาระบุโครงการที่ แตก phrase \n"
        "• กรุณาบันทึกข้อมูลโครงการก่อน\n"
        "• key มีการ update ไปก่อนหน้านี้แล้ว\n\n"
        "เมื่อ SAP ล่ม: ไม่มีข้อความใดเลย",
        40, 580, 250, 200, fs=11)
    return d, "CL_flow_project", "arrowFlowPj"


# =====================================================================
# 5. CL_flow_stock — CL5I030 + CL5I040 + batch (notes/05 §2, §3)
# =====================================================================
def flow_stock():
    d = D("CL_flow_stock", 1640, 1200)
    A, AW = 40, 380      # CL5I030 column
    AE, AEW = 450, 300   # its messages
    B, BW = 830, 380     # CL5I040 column
    BE, BEW = 1240, 360  # its messages

    d.n("h1", "process", "CL5I030 แก้ไขสถานะบ้าน (เช่าเหมา)", A, 40, AW, 44, fs=13)
    d.n("h2", "process", "CL5I040 ปรับลดหน่วย (ยกเลิก Stock)", B, 40, BW, 44, fs=13)

    # --- CL5I030 ---
    d.n("s1", "start", "เลือกโครงการ / แบบบ้าน / ช่วงบ้านเลขที่\nและสถานะเดิม แล้วค้นหา", A, 110, AW, 60, fs=11.5)
    d.n("s2", "decision", "สถานะเดิมที่เลือก = 2 ตัดสต๊อค?", A + 30, 206, AW - 60, 88, fs=11.5)
    d.n("s2x", "error", "ไม่อนุญาติให้ทำการแก้ไขสถานะ\nผ่านโปรแกรม  กรุณาตรวจสอบกับ SAP\nก่อนการแก้ไขสถานะบ้าน", AE, 210, AEW, 76, fs=11)
    d.n("s3", "process", "แสดงรายการบ้าน — SQL คนละชุดตามสถานะเดิม\n0: join CT_CONTRACT + CT_LEASE_ITEM (สัญญาเช่าเหมา)\n1: cl_stock_item ที่ไม่มีสัญญา active", A, 326, AW, 76, fs=11)
    d.n("s4", "decision", "ติ๊กรายการ และสถานะใหม่ ≠ สถานะเดิม?", A + 30, 438, AW - 60, 92, fs=11.5)
    d.n("s4x", "error", "ไม่มีข้อมูลที่จะทำการแก้ไข\nกรุณาเลือกรายการที่จะแก้ไขก่อน\nหรือแจ้งว่าสถานะเดิม = สถานะใหม่", AE, 442, AEW, 76, fs=11)
    d.n("s5", "decision", "เป็นการเปลี่ยน 0 ↔ 2 หรือไม่", A + 30, 570, AW - 60, 88, fs=11.5)
    d.n("s5x", "error", "ไม่จัดทำโปรแกรม  ไปเพิ่มงาน\nในการตรวจสอบกับ SAP\nก่อนการแก้ไขสถานะบ้าน", AE, 574, AEW, 76, fs=11)
    d.n("s6", "decision", "MAT_TYPE = ZREN และผลตรวจ stock จาก SAP\nตรงกับทิศทางที่จะเปลี่ยน?", A + 30, 698, AW - 60, 96, fs=11.5)
    d.n("s6x", "error", "ไม่สามารถเปลี่ยนสถานะได้\nเนื่องจากบ้านไม่ว่าง  /  เนื่องจากมีสัญญาในระบบ\n(หยุดทั้งชุด แถวก่อนหน้าเปลี่ยนไปแล้ว)", AE, 702, AEW, 84, fs=11)
    d.n("s7", "io", "UPDATE CL_STOCK_ITEM SET stock_status = 0 / 1\nไม่บันทึก USER_ID และ LAST_DATE", A, 834, AW, 64, fs=11)
    d.n("s8", "ext", "BAPI_GOODSMVT_CREATE\nmove type 344 (0→1) / 343 (1→0)", A, 930, AW, 60, fs=11.5)
    d.n("s9", "error", "SAP ล้มเหลว: แถวใน Oracle เปลี่ยนไปแล้ว\nไม่มี transaction ร่วม และการเขียน CT_DUE_LOG\nถูก comment ไว้ — ร่องรอยเหลืออยู่ในไฟล์ log เท่านั้น", AE, 930, 370, 76, fs=11)
    d.n("s10", "start", "แจ้ง 'แก้ไขข้อมูลเรียบร้อยแล้ว'", A, 1026, AW, 50, fs=12)

    d.e("s1", "s2", "", color=E_SYS)
    d.e("s2", "s2x", "ใช่", exit="right", entry="left", color=E_BAD)
    d.e("s2", "s3", "ไม่ใช่", color=E_SYS)
    d.e("s3", "s4", "", color=E_SYS)
    d.e("s4", "s4x", "ไม่ผ่าน", exit="right", entry="left", color=E_BAD)
    d.e("s4", "s5", "ผ่าน", color=E_SYS)
    d.e("s5", "s5x", "ใช่", exit="right", entry="left", color=E_BAD)
    d.e("s5", "s6", "ไม่ใช่", color=E_SYS)
    d.e("s6", "s6x", "ไม่ผ่าน", exit="right", entry="left", color=E_BAD)
    d.e("s6", "s7", "ผ่าน", color=E_USER)
    d.e("s7", "s8", "", color=E_SAP)
    d.e("s8", "s9", "", exit="right", entry="left", color=E_BAD)
    d.e("s8", "s10", "", color=E_SYS)

    # --- CL5I040 ---
    d.n("t1", "start", "เลือกโครงการ / แบบบ้าน / ช่วงบ้านเลขที่\n(ค้นหาทันทีเมื่อปิด LOV 'ถึง')", B, 110, BW, 60, fs=11.5)
    d.n("t2", "process", "query: เฉพาะแถวที่ยังไม่ถูกยกเลิก\nและไม่มีสัญญา active (CONTRACT_TYPE1 is null)", B, 206, BW, 64, fs=11)
    d.n("t3", "decision", "พบข้อมูลหรือไม่", B + 30, 306, BW - 60, 88, fs=11.5)
    d.n("t3x", "error", "ไม่พบข้อมูลที่ต้องการค้นหา เนื่องจาก\nยังมีสัญญาที่ Active อยู่ หรือบ้านนี้เป็น\nปิดสัญญาโอนกรรมสิทธิ์ไปแล้ว", BE, 310, BEW, 76, fs=11)
    d.n("t4", "decision", "ติ๊กอย่างน้อย 1 รายการ?", B + 30, 438, BW - 60, 88, fs=11.5)
    d.n("t4x", "error", "ยังไม่ได้เลือกรายการ", BE, 450, BEW, 50, fs=11.5)
    d.n("t5", "io", "UPDATE CL_STOCK_ITEM\nSET delete_flag = 'Y', last_date = sysdate\nทีละแถว — ไม่บันทึก USER_ID", B, 570, BW, 76, fs=11)
    d.n("t6", "error", "เปิด connection ใหม่ทุกแถวและไม่ปิด (leak)\nล้มเหลวกลางทาง = แถวก่อนหน้าถูกยกเลิกไปแล้ว\nแจ้งสำเร็จแม้ไม่มีแถวใดถูกแก้จริง", BE, 570, BEW, 76, fs=11)
    d.n("t7", "start", "แจ้ง 'แก้ไขข้อมูลเรียบร้อยแล้ว'", B, 690, BW, 50, fs=12)
    d.n("t8", "note",
        "ผลต่อโมดูลอื่น:\n"
        "• แถวยังอยู่ในตาราง และยังคงค่า STOCK_STATUS เดิม\n"
        "• ทุก query ของทุกโมดูลต้องกรอง DELETE_FLAG เอง\n"
        "• เกิดคู่ซ้ำของ PROJ_ID+MODEL_CODE+HOUSE_NO\n"
        "• ไม่มีงาน batch ใดตรวจ DELETE_FLAG เลย",
        B, 770, BW + 20, 108, fs=11)

    d.e("t1", "t2", "", color=E_SYS)
    d.e("t2", "t3", "", color=E_SYS)
    d.e("t3", "t3x", "ไม่พบ", exit="right", entry="left", color=E_BAD)
    d.e("t3", "t4", "พบ", color=E_SYS)
    d.e("t4", "t4x", "ไม่ติ๊ก", exit="right", entry="left", color=E_BAD)
    d.e("t4", "t5", "ติ๊กแล้ว", color=E_USER)
    d.e("t5", "t6", "", exit="right", entry="left", color=E_BAD)
    d.e("t5", "t7", "", color=E_SYS)
    d.e("t7", "t8", "", color="#999999")

    # --- batch band ---
    d.n("bt", "batch",
        "งาน batch 10 คลาส (B-1…B-12) เขียน CL_STOCK_ITEM.STOCK_STATUS ทับเมื่อใดก็ได้ — "
        "มีเพียง ProcessCloseContractUtils:611 ที่ตรวจเงื่อนไข และไม่มีคลาสใดตรวจ DELETE_FLAG",
        40, 1120, 1560, 60, fs=12)
    d.e("bt", "s7", "เขียนทับสถานะที่เพิ่งแก้", exit="top", entry="left", exit_off=-0.42,
        pts=[(20, 1120), (20, 866)], lpos=(210, 1096), color=E_BAD, width=1.8, dashed=True)
    d.e("bt", "t8", "ไม่มีงาน batch ใดตรวจ DELETE_FLAG", exit="top", entry="bottom", exit_off=0.42,
        pts=[(1608, 940), (1030, 940)], lpos=(1330, 940), color=E_BAD, width=1.8, dashed=True)
    return d, "CL_flow_stock", "arrowFlowSt"


# =====================================================================
# 6. CL_flow_bank_payment — CL1I050 → CL1I051 → CL2I010 → PM (notes/04)
# =====================================================================
def flow_bank_payment():
    d = D("CL_flow_bank_payment", 1660, 1010)

    # track 1 — CL1I050 refresh
    d.n("k0", "lane", "ขั้นตอนที่ 1  ดึงข้อมูลธนาคารจาก SAP (CL1I050 — ไม่มีการคีย์เอง)", 40, 50, 1580, 200, fs=13)
    d.n("b1", "start", "ผู้ใช้กดปุ่ม Refresh", 70, 110, 240, 56, fs=12)
    d.n("b2", "ext", "BAPI_ZAP_I_004\n(BANK_CTRY = 'TH')", 350, 106, 250, 64, fs=12)
    d.n("b3", "decision", "SAP ส่งรายการมากี่แถว", 640, 100, 260, 76, fs=12)
    d.n("b4", "io", "DELETE FROM Cl_BANK\nแล้ว insert ใหม่ทีละแถว", 950, 106, 280, 64, fs=11.5)
    d.n("b5", "error", "ถ้าได้ 0 แถว: ตารางถูกลบจนว่าง\nแล้วยังแจ้ง 'ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว'", 950, 188, 640, 52, fs=11.5)
    d.n("b6", "io", "CL_BANK\n(ธนาคาร + สาขา + DELETE_FLAG จาก SAP)", 1290, 100, 300, 76, fs=11.5)

    d.e("b1", "b2", "", color=E_USER)
    d.e("b2", "b3", "", color=E_SAP)
    d.e("b3", "b4", "มีข้อมูล", color=E_SYS)
    d.e("b3", "b5", "ว่างเปล่า", exit="bottom", entry="left", pts=[(770, 214)], lpos=(830, 214), color=E_BAD)
    d.e("b4", "b6", "", color=E_SYS)

    # track 2 — CL1I051
    d.n("k1", "lane", "ขั้นตอนที่ 2  เปิดบัญชีธนาคารของการเคหะ (CL1I051)", 40, 280, 1580, 260, fs=13)
    d.n("c1", "start", "กรอกข้อมูลบัญชี\nแนบไฟล์ PDF 1 ไฟล์", 70, 340, 240, 64, fs=11.5)
    d.n("c2", "decision", "แนบไฟล์แล้วหรือยัง\nและมีไฟล์เดิมค้างอยู่หรือไม่", 350, 334, 280, 88, fs=11.5)
    d.n("c2x", "error", "กรุณา Upload File ก่อนบันทึกข้อมูล\nกรุณาลบไฟล์เดิมก่อน แนบได้ครั้งละ 1 ไฟล์เท่านั้น \n(บังคับทุกครั้งแม้เป็นการแก้ไข)", 350, 442, 400, 76, fs=11)
    d.n("c3", "decision", "วัตถุประสงค์ = 31\nต้องระบุวงเงินสดย่อย", 680, 334, 250, 88, fs=11.5)
    d.n("c4", "io", "PM_MAPPING_BANK คู่ S + H (ตารางของโมดูล PM)\nCL_ACCOUNT (เฉพาะวัตถุประสงค์ ≠ 99, insert อย่างเดียว)\nFW_FILE (ไฟล์แนบ)", 970, 330, 400, 84, fs=11)
    d.n("c5", "state", "PM ออกใบแจ้งหนี้ / รับชำระ\nOD · LOV 5 รายการ · รายงาน CL1R051", 1400, 334, 200, 76, fs=11)
    d.n("c6", "error", "แก้ไขภายหลัง: ธนาคาร · สาขา · หน่วยงานขอเปิดบัญชี · วงเงินสดย่อย\nหน้าจอรับค่าและตรวจสอบให้ แต่คำสั่ง update ไม่มีคอลัมน์เหล่านี้ — ค่าที่แก้หายไปเงียบ ๆ\nและ CL_ACCOUNT ถูกล้างทั้งตารางโดยหน้าจอ PM0I010", 800, 440, 800, 80, fs=11)

    d.e("b6", "c1", "ใช้เป็น LOV ธนาคาร/สาขา", exit="bottom", entry="top", pts=[(1440, 262), (190, 262)],
        lpos=(820, 262), color=E_SYS, dashed=True)
    d.e("c1", "c2", "", color=E_USER)
    d.e("c2", "c2x", "ไม่ผ่าน", exit="bottom", entry="top", color=E_BAD)
    d.e("c2", "c3", "ผ่าน", color=E_SYS)
    d.e("c3", "c4", "ผ่าน", color=E_SYS)
    d.e("c4", "c5", "", color=E_SYS)
    d.e("c4", "c6", "", exit="bottom", entry="top", entry_off=0.25, color=E_BAD)

    # track 3 — CL2I010 -> PM
    d.n("k2", "lane", "ขั้นตอนที่ 3  ลงทะเบียนช่องรับชำระของเครื่อง counter (CL2I010) และการใช้งานจริงในโมดูล PM", 40, 570, 1580, 300, fs=13)
    d.n("p1", "start", "ผู้ดูแลบันทึกหน่วยงาน +\nช่องรับชำระ + MAC Address", 70, 630, 250, 64, fs=11.5)
    d.n("p2", "decision", "MAC ซ้ำในระบบหรือไม่\n(ตรวจทั้งระบบ ไม่แยกหน่วยงาน)", 360, 624, 300, 88, fs=11.5)
    d.n("p2x", "error", "มีข้อมูล Mac Address นี้อยู่แล้ว", 360, 736, 300, 50, fs=11.5)
    d.n("p3", "io", "CL_COUNTER_PAYMENT_CHANNEL\n(BP_CODE + COUNTER_CHANNEL, ลบได้จริง)", 700, 626, 340, 68, fs=11)
    d.n("p4", "process", "PM2I010 ตรวจตอนเปิดโปรแกรมรับชำระ\nใช้ MAC ที่ตัด 2 ตัวท้าย + BP_CODE ของผู้ล็อกอิน", 1080, 620, 520, 68, fs=11.5)
    d.n("p5", "decision", "พบแถวของเครื่องนี้?", 1160, 712, 320, 80, fs=11.5)
    d.n("p6", "start", "ได้เลขช่องรับชำระ → ดึงช่วงเลขที่ใบเสร็จจาก PM_FEBILL", 1080, 812, 520, 46, fs=11.5)
    d.n("p6x", "error", "ไม่สามารถใช้งานโปรแกรมรับชำระ เนื่องจาก\nยังไม่กำหนดช่องรับชำระ ถ้ามีข้อสงสัย\nกรุณาติดต่อผู้ดูแลระบบงาน", 690, 796, 370, 74, fs=11)

    d.e("p1", "p2", "", color=E_USER)
    d.e("p2", "p2x", "ซ้ำ", color=E_BAD)
    d.e("p2", "p3", "ไม่ซ้ำ", exit="right", entry="left", color=E_SYS)
    d.e("p3", "p4", "", exit="right", entry="left", color=E_SYS)
    d.e("p4", "p5", "", color=E_SYS)
    d.e("p5", "p6", "พบ", color=E_SYS)
    d.e("p5", "p6x", "ไม่พบ", exit="left", entry="right", color=E_BAD)

    d.n("n", "note",
        "สิ่งที่ต้องเตรียมก่อนใช้งานจริง: (1) ต้องกด Refresh ที่ CL1I050 อย่างน้อยหนึ่งครั้ง มิฉะนั้น LOV ธนาคารว่าง  "
        "(2) ทุกเครื่องที่รับชำระต้องมีแถวใน CL2I010 มิฉะนั้นโปรแกรมรับชำระของ PM เปิดไม่ได้ทั้งโปรแกรม  "
        "(3) โมดูล OD อ่านสำเนา CL_BANK ที่ cache ไว้ตั้งแต่ตอนเปิดเครื่องแม่ข่าย — แก้ที่ CL1I050 แล้วต้อง restart จึงจะเห็น",
        40, 900, 1580, 84, fs=11.5)
    return d, "CL_flow_bank_payment", "arrowFlowBk"


# =====================================================================
# 7. CL_flow_custcode — CL4I010 (notes/05 §1)
# =====================================================================
def flow_custcode():
    d = D("CL_flow_custcode", 1560, 1120)
    X, W = 300, 460
    XD, WD = 350, 360
    XE, WE = 880, 500

    d.n("q1", "start", "CL4I010: เลือกเงื่อนไข + พิมพ์เงื่อนไข SQL เพิ่มเองได้\nแล้วกด 'ตรวจสอบรายการ'", X, 40, W, 60, fs=11.5)
    d.n("q1n", "noteR", "เงื่อนไขที่ผู้ใช้พิมพ์ถูกต่อท้าย SQL ตรง ๆ\nผู้ใช้ที่เปิดเมนูนี้ได้ ดึงสัญญาใดในระบบก็ได้", XE, 40, WE, 56, fs=11)
    d.n("q2", "io", "ตารางรายการสัญญาบนหน้าจอ (เก็บไว้ในเซสชัน)\nแจ้ง 'มีข้อมูลสัญญาทั้งหมด : N สัญญา'", X, 130, W, 60, fs=11.5)
    d.n("q3", "start", "กด 'ประมวลผล' — ทำงานทีละสัญญาจากตารางเดิม", X, 220, W, 50, fs=12)
    d.n("q4", "process", "ค้นข้อมูลประกอบ 5 รายการต่อสัญญา\nPROJ_CODE · MODEL_CODE · CONTRACT_NO · ชื่อจังหวัด · คำนำหน้าชื่อ", X, 300, W, 68, fs=11)
    d.n("q4x", "error", "ถ้า 3 รายการแรกล้มเหลว → ยกเลิกทั้งชุดกลางคัน\nสัญญาที่ส่ง SAP ไปแล้วยังคงอยู่ใน SAP\nข้อความ: ไม่พบ ContractNo ของสัญญา =…", XE, 300, WE, 68, fs=11)
    d.n("q5", "decision", "สัญญานี้มีรหัสลูกค้า (CUST_CODE) แล้วหรือยัง", XD, 400, WD, 92, fs=11.5)
    d.n("q6", "ext", "มีแล้ว → ZAR_I_002 + ZAR_I_003\nแก้ไขข้อมูลลูกค้าใน SAP อย่างเดียว\nไม่มีการเขียนกลับลงฐานข้อมูล", X, 522, W, 74, fs=11)
    d.n("q7", "ext", "ยังไม่มี → ZAR_I_001 สร้างลูกค้าใหม่ใน SAP", XE, 522, WE, 50, fs=11.5)
    d.n("q8", "io", "UPDATE CT_CONTRACT SET CUST_CODE = รหัสที่ SAP คืนมา\n(ตารางของโมดูล CT — ไม่บันทึกผู้แก้ ไม่มี audit)", XE, 596, WE, 60, fs=11)
    d.n("q9", "decision", "SAP ตอบกลับเป็นข้อผิดพลาดหรือไม่", XD, 690, WD, 88, fs=11.5)
    d.n("q10", "process", "เก็บข้อความไว้ + เขียน CT_DUE_LOG (DUE_TYPE='E')\nแล้วทำสัญญาถัดไปต่อ (ไม่หยุดทั้งชุด)", XE, 700, WE, 64, fs=11)
    d.n("q11", "start", "ครบทุกสัญญา", X, 812, W, 46, fs=12)
    d.n("q12", "process", "ไม่มีข้อผิดพลาด → ล้างทั้งสองตาราง\nแจ้งข้อความรหัส 00001", X, 890, W, 60, fs=11.5)
    d.n("q13", "error", "มีข้อผิดพลาด → แสดงตารางข้อผิดพลาดจาก CT_DUE_LOG\n(ไม่กรองวันที่ จึงเห็นข้อผิดพลาดเก่าของสัญญานั้นทั้งหมด)\nและเขียนไฟล์ D:/ct_offline_messages/create_cust_error.txt", XE, 880, WE, 76, fs=11)

    d.e("q1", "q2", "", color=E_USER)
    d.e("q2", "q3", "", color=E_SYS)
    d.e("q3", "q4", "", color=E_USER)
    d.e("q4", "q4x", "ล้มเหลว", exit="right", entry="left", color=E_BAD)
    d.e("q4", "q5", "", color=E_SYS)
    d.e("q5", "q6", "มีแล้ว", color=E_SAP)
    d.e("q5", "q7", "ยังไม่มี", exit="right", entry="left", pts=[(820, 446)], lpos=(820, 446), color=E_SAP)
    d.e("q7", "q8", "", color=E_SYS)
    d.e("q6", "q9", "", color=E_SYS)
    d.e("q8", "q9", "", exit="left", entry="top", pts=[(800, 626)], entry_off=0.3, color=E_SYS)
    d.e("q9", "q10", "มีข้อผิดพลาด", exit="right", entry="left", color=E_BAD)
    d.e("q9", "q11", "สำเร็จ", color=E_SYS)
    d.e("q10", "q11", "ทำสัญญาถัดไป", exit="bottom", entry="right", pts=[(1130, 835)], lpos=(1000, 835),
        color=E_BATCH, dashed=True)
    d.e("q11", "q12", "", color=E_SYS)
    d.e("q11", "q13", "", exit="bottom", entry="top", exit_off=0.4, entry_off=-0.4, color=E_BAD)

    d.n("nq", "note",
        "สรุปสำหรับผู้ใช้:\n"
        "• หน้าจอนี้ 'สร้างรหัสลูกค้าในสัญญา' คือการส่งข้อมูลลูกค้าไปสร้างใน SAP แล้วนำรหัสที่ได้กลับมาใส่ในสัญญา\n"
        "• สัญญาที่มีรหัสลูกค้าอยู่แล้วจะถูกส่งไปแก้ไขข้อมูลใน SAP ด้วย โดยหน้าจอไม่แจ้งให้ทราบ\n"
        "• ไม่มีการตรวจสิทธิ์ ไม่มีสถานะกำกับ และเมื่อสำเร็จหน้าจอจะถูกล้าง จึงไม่มีบันทึกว่าส่งสัญญาใดไปบ้าง\n"
        "  นอกจากไฟล์ log บนเครื่องแม่ข่าย (D:/ct_offline_messages/create_cust_error.txt)",
        40, 990, 1480, 100, fs=11.5)
    d.n("nq2", "note",
        "ข้อมูลที่ส่งไป SAP\nต่อหนึ่งสัญญา:\n"
        "• ชื่อ-ที่อยู่ลูกค้า\n• เลขบัตรประชาชน\n  (เติม 0 ให้ครบ 13)\n• โครงการ / แบบบ้าน\n"
        "• ประเภทลูกหนี้\n• บัญชีธนาคาร\n• สถานะสัญญา / ลูกค้า",
        40, 400, 220, 200, fs=11)
    return d, "CL_flow_custcode", "arrowFlowCc"


# =====================================================================
# 8. CL_er_diagram (notes/06 §13 — 3 real FKs solid, everything else
#    application-enforced; CL-prefixed-but-not-CL-owned in its own group)
# =====================================================================
def er_diagram():
    d = D("CL_er_diagram", 1700, 1030)

    d.n("proj", "table", "CL_PROJECT", 560, 60, 340, 176, fs=13, sub=[
        "PK  PROJ_ID", "PROJ_CODE  (รหัสที่ผู้ใช้เห็น)",
        "★ PROJ_STATUS  8 รหัส แต่มีผู้ตั้งค่าเดียว (โมดูล RD)",
        "★ GO_LIVE_FLAG  มีสองความหมายในประวัติ",
        "PROJ_TYPE / SUB_PROJ_TYPE / PLAN_PROJ_TYPE",
        "INTERFACE_STATUS  (ไม่ใช่สถานะ — รหัสระบบเก่า",
        "  หรือ PROJ_ID ของโครงการแม่)",
        "BP_CODE · SALE_AGENCY · POST_AGENCY"])
    d.n("model", "table", "CL_MODEL  (แบบบ้าน)", 100, 300, 320, 96, fs=13, sub=[
        "PK  PROJ_ID + MODEL_ID", "MODEL_CODE  (4 หลัก)", "MODEL_NAME", "แถวว่าง '0000' ถูกสร้างอัตโนมัติ"])
    d.n("sub", "table", "CL_SUB_MODEL  (ทำเล/ชั้น)", 100, 440, 320, 96, fs=13, sub=[
        "PK  PROJ_ID + SUB_MODEL_ID", "SUB_MODEL_CODE  (5 หลัก)", "SUB_MODEL_NAME", "แถวว่าง '00000' ถูกสร้างอัตโนมัติ"])
    d.n("stock", "table", "CL_STOCK_ITEM  (บ้านรายหลัง)", 560, 300, 340, 176, fs=13, sub=[
        "PK  CL_MATERIAL_NO  (รหัส material ของ SAP)",
        "PROJ_ID · MODEL_CODE · SUB_MODEL_CODE",
        "HOUSE_NO  (ตามผัง) / HOUSE_NO_ACT (ตามจริง)",
        "★ STOCK_STATUS  0 ว่าง · 1 จอง/เช่า · 2 ตัดสต๊อค",
        "                        · 3 ซ่อมปรับปรุง",
        "★ DELETE_FLAG = 'Y'  ยกเลิกหน่วยแล้ว",
        "★ MAT_TYPE  ZREN / ZSEL / Z050 / Z060",
        "AREA_SIZE · ACTUAL_AREA_SIZE"])
    d.n("cancel", "table", "CL_CANCEL_PROJ", 990, 60, 320, 96, fs=13, sub=[
        "PROJ_CANCEL_ID · PROJ_ID · DOC_NO",
        "★ CANCEL_STATUS 1 / 2  (เขียนตอน insert เท่านั้น)",
        "CT อ่านไปแปลงเป็น PO_REASON_CODE P62/P63"])
    d.n("cancelh", "table", "CL_CANCEL_PROJ_H", 990, 200, 320, 74, fs=13, sub=[
        "PK  PROJ_CANCEL_ID + CHG_SEQ", "ประวัติการแก้ไขใบขอยกเลิก"])
    d.n("bp", "table", "CL_BUSINESS_PLACE  (หน่วยงาน สช.)", 100, 600, 320, 96, fs=13, sub=[
        "BP_CODE  (ไม่มี PK ประกาศในฐานข้อมูล)", "BA_CODE", "BP_PROVINCE",
        "BA_CODE ถูกใช้เป็น plant ของ SAP"])
    d.n("ba", "table", "CL_BUSINESS_AREA", 560, 600, 300, 74, fs=13, sub=[
        "PK  BA_CODE", "ชื่อ Business Unit"])
    d.n("counter", "table", "CL_COUNTER_PAYMENT_CHANNEL", 560, 720, 300, 78, fs=13, sub=[
        "PK  BP_CODE + COUNTER_CHANNEL", "MAC_ADDRESS  (unique index)"])
    d.n("bank", "table", "CL_BANK  (ธนาคาร + สาขา รวมตารางเดียว)", 1390, 60, 300, 92, fs=12.5, sub=[
        "PK  BANK_CODE + BANK_BR_CODE", "BANK_NAME · BANK_BR_NAME",
        "DELETE_FLAG  (ค่าที่ SAP ส่งมา)"])
    d.n("acct", "table", "CL_ACCOUNT", 1390, 190, 300, 74, fs=12.5, sub=[
        "PK  ACC_CODE", "CL เพิ่มได้อย่างเดียว — PM0I010 ล้างทั้งตาราง"])
    d.n("ref", "table", "ตารางอ้างอิงอื่นของ CL", 1390, 300, 300, 190, fs=12.5, sub=[
        "CL_LOCATION  จังหวัด / อำเภอ", "CL_TITLE  คำนำหน้าชื่อ",
        "CL_HOLIDAY  วันหยุด (ใช้โดยงานค่าปรับ)", "CL_NHA  ที่อยู่ กคช.",
        "INITIAL_PROGRAM_CONFIG  ค่าเริ่มต้นระบบ", "CL_RUNNING  เลขที่รันนิ่ง (รวมเลขที่สัญญา CT)",
        "CL_ALERT_MESSAGE  ข้อความแจ้งเตือน", "CL_STOCK_MODIFY_LOG  log การแก้แบบบ้าน/ทำเล",
        "CL_STD_MODEL · CL_STD_SUB_MODEL (ไม่มีหน้าจอดูแล)",
        "CL_PROVINCE · CL_AMPHUR (ทะเบียนคู่ขนาน)"])

    d.e("model", "proj", "FK จริง", exit="right", entry="left", entry_off=-0.2, color=E_SYS, width=2.0)
    d.e("sub", "proj", "FK จริง", exit="right", entry="left", entry_off=0.25, color=E_SYS, width=2.0,
        pts=[(490, 488), (490, 190)], lpos=(490, 300))
    d.e("stock", "proj", "FK จริง", exit="top", entry="bottom", color=E_SYS, width=2.0)
    d.e("stock", "model", "+ MODEL_CODE", exit="left", entry="right", color="#999999", dashed=True,
        lpos=(490, 372))
    d.e("stock", "sub", "PROJ_ID + SUB_MODEL_CODE", exit="left", entry="right", exit_off=0.3,
        pts=[(470, 440)], lpos=(490, 462), color="#999999", dashed=True)
    d.e("cancel", "proj", "PROJ_ID", exit="left", entry="right", color="#999999", dashed=True)
    d.e("cancelh", "cancel", "PROJ_CANCEL_ID", exit="top", entry="bottom", color="#999999", dashed=True)
    d.e("bp", "ba", "BA_CODE", exit="right", entry="left", color="#999999", dashed=True)
    d.e("counter", "bp", "BP_CODE", exit="left", entry="bottom", pts=[(470, 759)], lpos=(470, 740),
        color="#999999", dashed=True)
    d.e("proj", "bp", "BP_CODE", exit="left", entry="top", pts=[(60, 148), (60, 560), (260, 560)],
        lpos=(60, 400), color="#999999", dashed=True)
    d.e("acct", "bank", "BANK_CODE (ตามการใช้งาน)", exit="top", entry="bottom", color="#999999", dashed=True)

    d.n("g_other", "group", "ตารางชื่อขึ้นต้น CL_ แต่โมดูลอื่นเป็นเจ้าของ (ห้ามย้ายมาไว้กับ CL โดยไม่ถามเจ้าของ)",
        940, 560, 750, 250, fs=12)
    d.n("o1", "note",
        "PM เป็นเจ้าของ: CL_ACCOUNT (PM0I010 ลบทั้งตารางแล้วโหลดใหม่)\n"
        "                        CL_OLD_* · CL_TAX_BR · CL_BANK_TRANSFER\n"
        "PC เป็นเจ้าของ: CL_STOCK_CHG · CL_UR_RMK · CL_REASON_RMK\n"
        "CT เป็นเจ้าของ: CL_STOCK_CANCEL · CL_MAPPING_LAND · CL_ZONE\n"
        "                        CL_FORM_PETITION\n"
        "Batch เป็นเจ้าของ: CL_AUTO_PROCESS_LOG (ไม่มีหน้าจอ CL ใดแตะ\n"
        "                        แต่เป็นตัวเปิดงานบอกเลิก/เพิกถอน 6 งาน)",
        960, 596, 710, 130, fs=11.5)
    d.n("o2", "noteR",
        "และมีตารางชื่อขึ้นต้น CL_ อีก 39 ตาราง ที่ไม่ถูกอ้างถึงจากโปรแกรมส่วนใดเลย (OQ-F3) — ต้องตรวจจำนวนแถวจริงก่อนตัดสินใจย้าย",
        960, 736, 710, 56, fs=11.5)

    d.n("nk", "note",
        "วิธีอ่าน: เส้นทึบ = foreign key ที่ประกาศไว้จริงในฐานข้อมูล (ทั้งฐานข้อมูลมี FK เพียง 18 รายการ และ 3 เส้นนี้คือทั้งหมดที่อยู่บนตารางของ CL)\n"
        "เส้นประ = ความสัมพันธ์ที่บังคับด้วยโปรแกรมเท่านั้น — ฐานข้อมูลไม่ได้ป้องกันข้อมูลกำพร้า   ·   ★ = คอลัมน์ที่ใช้ตัดสินใจทางธุรกิจ\n"
        "CL_STOCK_ITEM มีคู่ซ้ำของ PROJ_ID+MODEL_CODE+HOUSE_NO ได้ เพราะแถวที่ยกเลิก (DELETE_FLAG='Y') ยังอยู่ในตาราง",
        100, 850, 780, 96, fs=11.5)
    return d, "CL_er_diagram", "arrowEr"


# =====================================================================
# 9. CL_cross_module (notes/07 §11 — five distinct edge types,
#    CL_STOCK_ITEM as the hub with its inbound writers)
# =====================================================================
def cross_module():
    d = D("CL_cross_module", 1700, 1010)

    d.n("master", "io", "ตาราง master ของโมดูล CL\nCL_PROJECT · CL_MODEL · CL_SUB_MODEL · CL_TITLE\nCL_LOCATION · CL_BANK · CL_BUSINESS_* · CL_HOLIDAY",
        620, 120, 440, 96, fs=12)
    d.n("hub", "io", "CL_STOCK_ITEM  (จุดศูนย์กลางของความเชื่อมโยง)\nสถานะบ้านถูกเขียนจาก 21 จุด ใน 7 โมดูล + งาน batch",
        620, 400, 440, 88, fs=12.5)
    d.n("gateway", "error", "ช่องทางรัน SQL อะไรก็ได้ ของทั้งระบบ\nCLCtrlBean.selectString / forExecuteUpdate\n(PM ใช้เปิดโปรแกรมรับชำระ — ตัดทิ้งไม่ได้)",
        620, 620, 440, 84, fs=11.5)
    d.n("running", "io", "CL_RUNNING → ออกเลขที่ให้ทั้งระบบ\nรวมถึงเลขที่สัญญา CT_CONTRACT.CONTRACT_NO",
        620, 750, 440, 70, fs=11.5)

    left = [("ct", "CT ทำสัญญา\n1,429 การอ้างอิงตาราง CL", 60, 100),
            ("re", "RE จอง\n465 การอ้างอิง", 60, 230),
            ("pc", "PC ราคา / เช่า\n231 การอ้างอิง", 60, 360),
            ("pm", "PM รับชำระ\n329 การอ้างอิง", 60, 490),
            ("dm", "DM · OD · IN\nรวม 353 การอ้างอิง", 60, 620),
            ("rd", "RD จับสลาก\n41 การอ้างอิง", 60, 750)]
    for nid, label, x, y in left:
        d.n(nid, "state", label, x, y, 300, 74, fs=12)

    d.n("batch", "batch", "งาน Batch (nha.process.*)\n215 การอ้างอิง · 10 คลาสเขียนสถานะบ้าน", 1280, 400, 360, 80, fs=12)
    d.n("sap", "ext", "SAP\nรับ-ส่งข้อมูลบ้าน ธนาคาร ลูกค้า", 1280, 120, 360, 74, fs=12)
    d.n("lov", "state", "LOV ของทั้งระบบ (sqlLov.xml)\n120 จาก 288 รายการอ่านตาราง CL\nเปลี่ยนชื่อคอลัมน์ = พังตอนใช้งานจริง", 1280, 250, 360, 80, fs=11.5)
    d.n("outward", "io", "ตารางของโมดูลอื่นที่ CL เขียนลงไป\nCT_CONTRACT.CUST_CODE · CT_DUE_LOG\nCT_* 10 ตาราง และ PC_* / RE_* / DM_* (การเปลี่ยนคีย์)\nPM_MAPPING_BANK · FW_ORGANIZATION",
        1280, 600, 360, 110, fs=11.5)

    # (1) direct SQL into a CL table
    d.e("ct", "hub", "SQL ตรงเข้าตาราง CL", exit="right", entry="left", entry_off=-0.3,
        pts=[(500, 137), (500, 413)], lpos=(500, 300), color=E_SYS, width=2.0)
    d.e("pc", "hub", "", exit="right", entry="left", color=E_SYS, width=2.0)
    d.e("dm", "hub", "", exit="right", entry="left", entry_off=0.3, pts=[(540, 657), (540, 427)],
        color=E_SYS, width=2.0)
    d.e("ct", "master", "", exit="right", entry="left", color=E_SYS, width=2.0)
    # (2) calling a CL java method
    d.e("re", "hub", "เรียกเมธอดของ CL", exit="right", entry="left", entry_off=-0.1,
        pts=[(470, 267), (470, 435)], lpos=(470, 350), color=E_USER, dashed=True, width=1.8)
    # (3) calling a CL EJB method that exists only for that module
    d.e("rd", "master", "เมธอดใน EJB ของ CL ที่มีไว้ให้โมดูลอื่นโดยเฉพาะ\n(RD เป็นผู้ตั้ง PROJ_STATUS เพียงรายเดียว)",
        exit="right", entry="left", pts=[(430, 787), (430, 60), (900, 60)], lpos=(700, 60),
        color=E_BATCH, dashed=True, width=1.8)
    # (5) the arbitrary SQL gateway
    d.e("pm", "gateway", "ส่ง SQL ให้ CL รันแทน", exit="right", entry="left", pts=[(560, 527), (560, 662)],
        lpos=(560, 590), color=E_BAD, width=2.0)
    # (4) CL entity bean used by everyone
    d.e("running", "ct", "ออกเลขที่สัญญาให้ CT", exit="left", entry="bottom", pts=[(30, 785), (30, 60), (210, 60)],
        lpos=(150, 462), color=E_SAP, width=1.8)
    # batch + SAP + outward
    d.e("batch", "hub", "เขียนทับสถานะบ้าน", exit="left", entry="right", color=E_BATCH, width=2.0)
    d.e("hub", "sap", "รับข้อมูลบ้านจาก SAP / ส่ง goods movement", exit="top", entry="bottom",
        entry_off=-0.2, pts=[(1170, 420), (1170, 240)], lpos=(1140, 362), color=E_SAP, dashed=True)
    d.e("master", "lov", "", exit="right", entry="left", color="#999999", dashed=True)
    d.e("hub", "outward", "CL เขียนออกไปยังตารางของโมดูลอื่น", exit="bottom", entry="left",
        pts=[(840, 540), (1220, 540)], lpos=(1000, 540), color=E_USER, width=2.0, dashed=True)

    d.n("legend", "note",
        "รูปแบบเส้น (ตรงกับกลไกการเชื่อมต่อ 5 แบบ):\n"
        "เส้นทึบน้ำเงิน   = โมดูลอื่นสั่ง SQL เข้าตารางของ CL โดยตรง — CL ไม่รู้เลย\n"
        "เส้นประเขียว    = เรียกเมธอด Java ของ CL (91 จุดเรียกนอกโมดูล CL)\n"
        "เส้นประส้ม      = เรียกเมธอดใน EJB ของ CL ที่เขียนไว้ให้โมดูลนั้นโดยเฉพาะ (7 เมธอด)\n"
        "เส้นทึบม่วง     = ใช้ entity bean ของ CL ออกเลขที่รันนิ่ง (ฐานของทุก session bean)\n"
        "เส้นทึบแดง     = ส่งข้อความ SQL ให้ CL รันให้ (ใช้จริงในโปรแกรมรับชำระของ PM)",
        60, 850, 720, 140, fs=11.5)
    d.n("impact", "noteR",
        "ถ้าแก้โครงสร้างตาราง CL จะกระทบอะไร (5 อันดับแรก):\n"
        "1. เปลี่ยนคีย์/ชื่อคอลัมน์ CL_PROJECT → กระทบ 1,002 จุดทั่วระบบ + 36 LOV + 2 view\n"
        "2. เปลี่ยนชุดรหัส STOCK_STATUS → ต้องแก้ผู้เขียน 21 จุด ใน 7 โมดูล + batch พร้อมกัน\n"
        "3. ตัดช่องทางรัน SQL ของ CL ทิ้ง → โปรแกรมรับชำระของ PM หยุดทำงาน\n"
        "4. ล้าง CL_AUTO_PROCESS_LOG → งานบอกเลิก/เพิกถอน 6 งานหยุดโดยไม่มีข้อความ\n"
        "5. ล้าง CL_RUNNING → CT ออกเลขที่สัญญาซ้ำของเดิม",
        820, 850, 820, 140, fs=11.5)
    return d, "CL_cross_module", "arrowXm"


# =====================================================================
# 10. CL_case1..8 — one per scenario of the user document (notes/08 §8.3)
#     Business language only; every red box carries the verbatim message.
# =====================================================================
def _case(name, w, h):
    return D(name, w, h)


def case1():
    d = _case("CL_case1", 1460, 470)
    d.n("a", "start", "เจ้าหน้าที่กรอกข้อมูลโครงการใหม่\nและแบบบ้าน / ทำเล (CL1I020)", 40, 60, 300, 72, fs=12)
    d.n("b", "process", "กดบันทึก — ระบบขอรายการบ้าน\nทั้งโครงการจาก SAP ทันที", 390, 60, 300, 72, fs=12)
    d.n("c", "decision", "SAP ตอบกลับหรือไม่", 750, 50, 250, 92, fs=12.5)
    d.n("d", "process", "ได้รายการบ้าน → บันทึกโครงการ\nพร้อมบ้านทุกหลังและสถานะเริ่มต้น", 1100, 60, 330, 72, fs=12)
    d.n("e", "start", "พร้อมให้ RE จอง และ CT ทำสัญญา", 1100, 180, 330, 56, fs=12)
    d.n("f", "error", "ไม่มีข้อความเตือนใด ๆ\nหน้าจอแจ้งว่าบันทึกสำเร็จ", 740, 200, 280, 72, fs=12)
    d.n("g", "error", "โครงการมีอยู่ในระบบ แต่ไม่มีบ้านสักหลัง\nRE จองไม่ได้ · CT ทำสัญญาไม่ได้ · PC ตั้งราคาไม่ได้\nต้องลบโครงการแล้วบันทึกใหม่เมื่อ SAP กลับมา", 1100, 300, 330, 86, fs=11.5)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_SYS)
    d.e("c", "d", "ตอบกลับปกติ", color=E_SYS)
    d.e("d", "e", "", color=E_SYS)
    d.e("c", "f", "ติดต่อ SAP ไม่ได้", color=E_BAD)
    d.e("f", "g", "", exit="right", entry="left", color=E_BAD)
    d.n("m", "noteR",
        "ข้อความที่ระบบแสดงระหว่างทาง (คัดตามจริง):\n"
        "• รหัสโครงการนี้มีอยู่แล้ว\n• กรุณาระบุรหัสโครงการ / กรุณาระบุโครงการ\n"
        "• กรุณาระบุโครงการที่ แตก phrase \n• กรุณาบันทึกข้อมูลโครงการก่อน\n"
        "กรณี SAP ล่ม: ไม่มีข้อความใดเลย และหน้าจอแจ้งว่าบันทึกสำเร็จตามปกติ",
        40, 200, 660, 150, fs=12)
    return d, "CL_case1", "arrowC1"


def case2():
    d = _case("CL_case2", 1460, 700)
    d.n("a", "start", "เจ้าหน้าที่แก้สถานะบ้านเช่าเหมา\nเป็น 'ว่าง' ด้วย CL5I030", 40, 60, 300, 72, fs=12)
    d.n("b", "process", "ระบบบันทึกทันที และส่งรายการ\nคืนสต๊อกไปให้ SAP", 390, 60, 300, 72, fs=12)
    d.n("c", "io", "ตารางบ้านไม่ได้บันทึกว่า\nใครแก้และแก้เมื่อใด", 740, 60, 300, 72, fs=12)
    d.n("d", "start", "หน้าจอแจ้ง 'แก้ไขข้อมูลเรียบร้อยแล้ว'", 1090, 66, 330, 56, fs=12)
    d.n("e", "batch", "กลางคืน งานประมวลผลอัตโนมัติทำงาน\n(10 โปรแกรม เขียนสถานะบ้านได้)", 390, 240, 340, 72, fs=12)
    d.n("f", "batch", "เขียนสถานะทับตามข้อมูลสัญญา\nโดยไม่ทราบว่ามีคนเพิ่งแก้ด้วยมือ", 790, 240, 340, 72, fs=12)
    d.n("g", "error", "เช้าวันรุ่งขึ้น สถานะบ้านกลับไปเป็นค่าเดิม\nไม่มีบันทึกว่าใครเปลี่ยน และไม่มีข้อความแจ้ง", 790, 380, 340, 76, fs=12)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_SYS)
    d.e("c", "d", "", color=E_SYS)
    d.e("e", "f", "", color=E_BATCH)
    d.e("f", "g", "", color=E_BAD)
    d.e("d", "e", "คืนเดียวกันหรือคืนถัดไป", exit="bottom", entry="top", pts=[(1255, 200), (560, 200)],
        lpos=(900, 200), color=E_BATCH, dashed=True)
    d.n("m", "noteR",
        "สิ่งที่ต้องยืนยันกับทีม IT:\n"
        "• ไม่มีตารางเวลาการรันงานกลางคืนอยู่ในซอร์สโค้ดเลย จึงยังบอกไม่ได้ว่างานใดรันเวลาใด\n"
        "• มีเพียงงานปิดสัญญาเท่านั้นที่ตรวจเงื่อนไขก่อนเขียนทับ\n"
        "• หน่วยที่ถูก 'ปรับลดหน่วย' ไปแล้ว งานกลางคืนก็ยังเขียนสถานะให้ได้อยู่\n\n"
        "ข้อความที่พบบนหน้าจอ CL5I030 (คัดตามจริง):\n"
        "• ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากบ้านไม่ว่าง\n"
        "• ไม่สามารถเปลี่ยนสถานะได้ เนื่องจากมีสัญญาในระบบ\n"
        "• ไม่จัดทำโปรแกรม  ไปเพิ่มงานในการตรวจสอบกับ SAP ก่อนการแก้ไขสถานะบ้าน",
        40, 470, 1380, 200, fs=12)
    return d, "CL_case2", "arrowC2"


def case3():
    d = _case("CL_case3", 1460, 470)
    d.n("a", "start", "ต้องการยกเลิกหน่วยที่ไม่ได้ก่อสร้าง\nเลือกช่วงบ้านเลขที่ใน CL5I040", 40, 60, 320, 72, fs=12)
    d.n("b", "decision", "หน่วยเหล่านั้นมีสัญญาที่ยังใช้งานอยู่หรือไม่", 410, 50, 320, 92, fs=12)
    d.n("c", "error", "ไม่พบข้อมูลที่ต้องการค้นหา เนื่องจาก\nยังมีสัญญาที่ Active อยู่ หรือบ้านนี้เป็น\nปิดสัญญาโอนกรรมสิทธิ์ไปแล้ว", 410, 200, 320, 80, fs=11.5)
    d.n("d", "process", "ติ๊กรายการ แล้วกดตกลง\nระบบทำเครื่องหมายยกเลิกหน่วย", 780, 60, 320, 72, fs=12)
    d.n("e", "io", "หน่วยหายจากมุมมองของทุกโมดูล\nแต่แถวยังอยู่ในระบบพร้อมสถานะเดิม", 780, 190, 320, 72, fs=12)
    d.n("f", "process", "บันทึกใบขอยกเลิก/ปรับลดหน่วย\nที่ CL1I022 (แนบไฟล์ PDF 1 ไฟล์)", 1140, 60, 300, 72, fs=12)
    d.n("g", "start", "ออกรายงาน CL1R022\nโครงการยกเลิก / ปรับลดหน่วย", 1140, 190, 300, 72, fs=12)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "มี", color=E_BAD)
    d.e("b", "d", "ไม่มี", exit="right", entry="left", color=E_SYS)
    d.e("d", "e", "", color=E_SYS)
    d.e("f", "g", "", color=E_SYS)
    d.e("d", "f", "", exit="right", entry="left", color=E_SYS)
    d.n("m", "noteR",
        "จุดที่ต้องยืนยัน:\n"
        "• ระบบไม่บันทึกว่าใครเป็นผู้ยกเลิกหน่วย (บันทึกเฉพาะวันเวลา)\n"
        "• ถ้าติ๊กหลายร้อยรายการพร้อมกัน ระบบเดิมมีโอกาสค้างระหว่างทาง\n"
        "  และรายการที่ผ่านไปแล้วจะถูกยกเลิกไปเรียบร้อยแล้ว\n"
        "• ข้อความเมื่อยังไม่ได้เลือกรายการ: ยังไม่ได้เลือกรายการ\n"
        "• เมื่อสำเร็จ: แก้ไขข้อมูลเรียบร้อยแล้ว (แม้ไม่มีรายการใดถูกแก้จริง)",
        40, 200, 320, 220, fs=11)
    d.n("m2", "note",
        "งานประมวลผลอัตโนมัติไม่ได้ตรวจเครื่องหมาย 'ยกเลิกหน่วย' เลย\n"
        "จึงยังเขียนสถานะให้หน่วยที่ยกเลิกไปแล้วได้ — ต้องตรวจข้อมูลจริงว่ามีกี่แถว",
        780, 300, 660, 66, fs=11.5)
    return d, "CL_case3", "arrowC3"


def case4():
    d = _case("CL_case4", 1460, 440)
    d.n("a", "start", "เปิดเครื่องรับชำระที่เคาน์เตอร์\nแล้วเข้าโปรแกรมรับชำระของ PM", 40, 60, 320, 72, fs=12)
    d.n("b", "process", "ระบบอ่านหมายเลขเครื่อง (MAC)\nและหน่วยงานของผู้ล็อกอิน", 410, 60, 320, 72, fs=12)
    d.n("c", "decision", "เครื่องนี้ถูกลงทะเบียน\nช่องรับชำระไว้หรือยัง", 780, 50, 300, 92, fs=12)
    d.n("d", "start", "ลงทะเบียนแล้ว → ได้เลขช่องรับชำระ\nและช่วงเลขที่ใบเสร็จ  ใช้งานได้ตามปกติ", 1130, 60, 300, 72, fs=11.5)
    d.n("e", "error", "ไม่สามารถใช้งานโปรแกรมรับชำระ\nเนื่องจากยังไม่กำหนดช่องรับชำระ\nถ้ามีข้อสงสัย กรุณาติดต่อผู้ดูแลระบบงาน", 780, 190, 300, 80, fs=11.5)
    d.n("f", "process", "ผู้ดูแลระบบเพิ่มเครื่องที่ CL2I010\n(หน่วยงาน + ช่องรับชำระ + MAC)", 1130, 190, 300, 72, fs=12)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_SYS)
    d.e("c", "d", "", color=E_SYS)
    d.e("c", "e", "ยังไม่ได้ลงทะเบียน", color=E_BAD)
    d.e("e", "f", "", exit="right", entry="left", color=E_SYS)
    d.e("f", "d", "", exit="top", entry="bottom", color=E_USER)
    d.n("m", "noteR",
        "ข้อควรระวังที่พบในโปรแกรมเดิม:\n"
        "• ระบบใช้หมายเลขเครื่องโดย 'ตัดสองตัวท้ายออก' ก่อนค้นหา\n"
        "• ระบบค้นด้วยหน่วยงานของผู้ล็อกอิน ไม่ใช่หน่วยงานที่แสดงบนหน้าจอ CL2I010\n"
        "  ถ้าลงทะเบียนไว้คนละหน่วยงานกับผู้ใช้ เครื่องนั้นจะยังใช้งานไม่ได้\n"
        "• หมายเลขเครื่องต้องไม่ซ้ำทั้งระบบ ไม่ใช่แค่ในหน่วยงานเดียวกัน\n"
        "  (ข้อความเมื่อซ้ำ: มีข้อมูล Mac Address นี้อยู่แล้ว)\n"
        "• การลบช่องรับชำระเป็นการลบออกจริง ไม่มีประวัติเก็บไว้",
        40, 190, 700, 190, fs=11.5)
    return d, "CL_case4", "arrowC4"


def case5():
    d = _case("CL_case5", 1460, 430)
    d.n("a", "start", "ผู้ใช้กด Refresh ที่หน้าจอ\nข้อมูลธนาคาร (CL1I050)", 40, 60, 300, 72, fs=12)
    d.n("b", "process", "ระบบขอรายชื่อธนาคาร\nและสาขาทั้งหมดจาก SAP", 390, 60, 300, 72, fs=12)
    d.n("c", "decision", "SAP ส่งรายการมาครบหรือไม่", 740, 50, 300, 92, fs=12)
    d.n("d", "start", "รายชื่อธนาคารถูกแทนที่ด้วยชุดใหม่\nแจ้ง 'ทำการดึกข้อมูลจาก SAP เรียบร้อยแล้ว'", 1090, 60, 340, 72, fs=11.5)
    d.n("e", "error", "ถ้าไม่ได้รายการเลย: ระบบลบของเดิมทิ้งไปแล้ว\nและยังแจ้งข้อความเดียวกันว่าทำสำเร็จ", 740, 190, 340, 76, fs=11.5)
    d.n("f", "error", "ผลที่ตามมา: ช่องเลือกธนาคารว่างทั้งระบบ\nหน้าจอบัญชีธนาคาร (CL1I051) และงานรับชำระของ PM\nเลือกธนาคารไม่ได้ จนกว่าจะดึงจาก SAP ได้สำเร็จอีกครั้ง", 1090, 300, 340, 86, fs=11)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_SAP)
    d.e("c", "d", "ครบ", color=E_SYS)
    d.e("c", "e", "ไม่ได้เลย", color=E_BAD)
    d.e("e", "f", "", exit="right", entry="left", color=E_BAD)
    d.n("m", "noteR",
        "สิ่งที่ต้องยืนยัน:\n"
        "• หน้าจอนี้ไม่มีการเพิ่ม/แก้ธนาคารด้วยมือเลย — ข้อมูลมาจาก SAP อย่างเดียว\n"
        "• สถานะ 'ยกเลิก' ของธนาคารเป็นค่าที่ SAP ส่งมา ไม่ใช่ที่การเคหะกำหนด\n"
        "• โมดูล OD อ่านสำเนารายชื่อธนาคารที่จำไว้ตั้งแต่ตอนเปิดเครื่องแม่ข่าย\n"
        "  ถ้าดึงข้อมูลใหม่แล้ว OD จะยังเห็นของเดิมจนกว่าจะเปิดระบบใหม่",
        40, 190, 660, 160, fs=11.5)
    return d, "CL_case5", "arrowC5"


def case6():
    d = _case("CL_case6", 1460, 470)
    d.n("a", "start", "เปิดบัญชีธนาคารใหม่ของการเคหะ\nที่หน้าจอ CL1I051", 40, 60, 310, 72, fs=12)
    d.n("b", "decision", "แนบไฟล์เอกสาร (PDF)\nครั้งละ 1 ไฟล์แล้วหรือยัง", 400, 50, 300, 92, fs=12)
    d.n("c", "error", "กรุณา Upload File ก่อนบันทึกข้อมูล\nกรุณาลบไฟล์เดิมก่อน แนบได้ครั้งละ 1 ไฟล์เท่านั้น ", 400, 200, 380, 66, fs=11.5)
    d.n("d", "process", "ระบบสร้างข้อมูลบัญชีเป็นคู่\n(ด้านรับ + ด้านจ่าย) ให้ระบบรับชำระใช้งาน", 750, 60, 330, 72, fs=12)
    d.n("e", "start", "บันทึกข้อมูลเรียบร้อยแล้ว", 1130, 66, 300, 56, fs=12)
    d.n("f", "process", "ภายหลังผู้ใช้กลับมาแก้ไข ธนาคาร / สาขา /\nหน่วยงานขอเปิดบัญชี / วงเงินสดย่อย แล้วกดบันทึก", 750, 300, 380, 76, fs=11.5)
    d.n("g", "error", "หน้าจอแจ้งว่าบันทึกสำเร็จ\nแต่ค่าทั้งสี่ช่องนี้ไม่ถูกบันทึกจริง", 1170, 300, 260, 76, fs=11.5)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "ยังไม่ได้แนบ / มีไฟล์เดิมค้าง", color=E_BAD)
    d.e("b", "d", "แนบแล้ว", exit="right", entry="left", color=E_SYS)
    d.e("d", "e", "", color=E_SYS)
    d.e("e", "f", "ภายหลัง", exit="bottom", entry="top", pts=[(1280, 200), (940, 200)], lpos=(1110, 200),
        color=E_USER, dashed=True)
    d.e("f", "g", "", exit="right", entry="left", color=E_BAD)
    d.n("m", "noteR",
        "จุดที่ต้องยืนยันกับผู้ใช้:\n"
        "• การแก้ไขบัญชีเดิมก็ยังบังคับให้แนบไฟล์ใหม่ทุกครั้ง\n"
        "  และต้องลบไฟล์เดิมออกก่อน\n"
        "• วัตถุประสงค์ 31 ต้องระบุวงเงินสดย่อย\n"
        "  (ข้อความ: กรุณาระบุวงเงินสดย่อย)\n"
        "  แต่ถ้าแก้ยอดนี้ภายหลัง ระบบจะไม่บันทึกให้\n"
        "• เลขที่บัญชีถูกออกด้วยวิธี 'ค่าสูงสุด + 1'\n"
        "  ถ้าเปิดพร้อมกันสองเครื่องอาจได้เลขซ้ำกัน",
        40, 190, 330, 220, fs=11)
    return d, "CL_case6", "arrowC6"


def case7():
    d = _case("CL_case7", 1460, 470)
    d.n("a", "start", "เลือกเงื่อนไขสัญญาที่ต้องการ\nแล้วกด 'ตรวจสอบรายการ' (CL4I010)", 40, 60, 320, 72, fs=12)
    d.n("b", "process", "ระบบแสดงรายการสัญญา\n'มีข้อมูลสัญญาทั้งหมด : N สัญญา'", 410, 60, 320, 72, fs=12)
    d.n("c", "process", "กด 'ประมวลผล' — ระบบส่งข้อมูลลูกค้า\nไปสร้างใน SAP ทีละสัญญา", 780, 60, 330, 72, fs=12)
    d.n("d", "decision", "SAP รับสัญญานี้หรือไม่", 1140, 50, 290, 92, fs=12)
    d.n("e", "start", "ได้รหัสลูกค้ากลับมา\nและถูกบันทึกลงในสัญญา", 1140, 190, 290, 66, fs=12)
    d.n("f", "error", "สัญญาที่ SAP ปฏิเสธจะถูกข้ามไป\nแล้วทำสัญญาถัดไปต่อจนครบ", 780, 190, 330, 66, fs=12)
    d.n("g", "error", "จบงาน: แสดงตารางข้อผิดพลาด\nซึ่งรวมข้อผิดพลาดเก่าของสัญญานั้นทุกครั้งที่เคยเกิด\nและเขียนไฟล์ไว้บนเครื่องแม่ข่าย", 780, 300, 330, 86, fs=11.5)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_USER)
    d.e("c", "d", "", color=E_SAP)
    d.e("d", "e", "รับ", exit="bottom", exit_off=0.15, color=E_SYS)
    d.e("d", "f", "ปฏิเสธ", exit="bottom", entry="right", exit_off=-0.35, pts=[(1183, 223)],
        lpos=(1183, 175), color=E_BAD)
    d.e("f", "g", "", color=E_BAD)
    d.n("m", "noteR",
        "จุดที่ต้องยืนยันกับผู้ใช้:\n"
        "• สัญญาที่มีรหัสลูกค้าอยู่แล้ว จะถูกส่งไป 'แก้ไข' ข้อมูลใน SAP โดยไม่แจ้งให้ทราบ\n"
        "• ถ้าค้นข้อมูลประกอบไม่สำเร็จ (เช่น ไม่พบเลขที่สัญญา) ระบบจะหยุดทั้งชุดกลางคัน\n"
        "  ข้อความ: ไม่พบ ContractNo ของสัญญา =…  ·  ไม่พบข้อมูล กรุณาตรวจสอบข้อมูลอีกครั้ง\n"
        "  สัญญาที่ส่งไปแล้วยังคงถูกสร้างไว้ใน SAP\n"
        "• เมื่อสำเร็จทั้งหมด หน้าจอจะถูกล้าง จึงไม่มีรายการว่าส่งสัญญาใดไปบ้าง\n"
        "• ผู้ใช้ที่เปิดเมนูนี้ได้ สามารถประมวลผลสัญญาใดในระบบก็ได้ (ไม่จำกัดหน่วยงาน)",
        40, 190, 700, 200, fs=11.5)
    return d, "CL_case7", "arrowC7"


def case8():
    d = _case("CL_case8", 1460, 450)
    d.n("a", "start", "ผู้ดูแลระบบบันทึกข้อความแจ้งเตือน\nพร้อมวันเริ่ม-วันสิ้นสุด (CL3I010)", 40, 60, 330, 72, fs=12)
    d.n("b", "process", "ผู้ใช้ที่ล็อกอินใหม่\nจะเห็นหน้าต่างแจ้งเตือนทันที", 420, 60, 320, 72, fs=12)
    d.n("c", "decision", "ผู้ใช้เปิดหน้าต่างนี้\nไปแล้วในรอบล็อกอินนี้หรือยัง", 790, 50, 300, 92, fs=12)
    d.n("d", "start", "ยังไม่เปิด → เห็นข้อความประกาศ\nพร้อมข้อความอัตโนมัติของงานสัญญา", 1140, 60, 290, 72, fs=11.5)
    d.n("e", "error", "ผู้ที่เปิดไปแล้วจะไม่เห็นข้อความใหม่\nจนกว่าจะออกจากระบบแล้วเข้าใหม่\n(ลิงก์เปิดซ้ำของโปรแกรมเดิมเสีย)", 790, 200, 300, 80, fs=11.5)
    d.n("f", "note", "หน้าต่างนี้ยังแสดงข้อความอัตโนมัติอีก 3 ชุดที่คำนวณสด\nจากงานสัญญา/การเงิน ซึ่งต่างกันตามหน่วยงานของผู้ใช้",
        1140, 200, 290, 80, fs=11)
    d.e("a", "b", "", color=E_USER)
    d.e("b", "c", "", color=E_SYS)
    d.e("c", "d", "", color=E_SYS)
    d.e("c", "e", "เปิดไปแล้ว", color=E_BAD)
    d.n("m", "noteR",
        "จุดที่ต้องยืนยัน:\n"
        "• ข้อความยาวได้ไม่เกิน 4000 ตัวอักษร (นับรวมรูปแบบตัวอักษรที่จัดไว้)\n"
        "  ข้อความ: ข้อความยาวเกินไป …ไม่เกิน 4000 ตัวอักษร…\n"
        "• ต้องกรอกให้ครบทุกช่อง: กรุณาระบุข้อมูลให้ครบถ้วน\n"
        "• การลบเป็นการลบออกจริง: ลบข้อมูลเรียบร้อยแล้ว\n"
        "• ข้อความเก่าที่หมดอายุแล้วไม่ถูกล้างออกจากระบบเลยตั้งแต่ปี 2560\n"
        "• หน้าต่างนี้ถูกเปิดครั้งแรกของทุกการล็อกอิน แม้ไม่มีประกาศใดเลย",
        40, 190, 700, 200, fs=11.5)
    return d, "CL_case8", "arrowC8"


DIAGRAMS = [state_stock_status, module_overview, activity_diagram,
            flow_project, flow_stock, flow_bank_payment, flow_custcode,
            er_diagram, cross_module,
            case1, case2, case3, case4, case5, case6, case7, case8]

if __name__ == "__main__":
    for fn in DIAGRAMS:
        dg, name, marker = fn()
        dg.write(name, marker)
