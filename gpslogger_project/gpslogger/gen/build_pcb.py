"""Build gpslogger.kicad_pcb from design.COMPS + exported netlist: placement, outline, stackup rules, zones."""
import os, re, sys, json, math, subprocess
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm, ToMM
import design

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
BW, BH = 100.0, 62.0                       # board size (mm)
RAILS = {'+3V3', '/VBAT_MOD', '/SYS', '/BAT', '/VBUS', '/VDD_EXT', '/VBUS_RAW', 'GND'}

# ---- fixed placements: ref -> (x, y, rot_deg, side)
FIXED = {
    'U1': (93.2, 17.0, 270, 'F'),        # antenna (module -y) points off the right board edge
    'U5': (30.0, 19.0, 0, 'F'),
    'J4': (23.0, 3.2, 0, 'F'), 'J5': (3.2, 12.0, 90, 'F'),
    'J3': (9.0, 34.0, 0, 'F'),
    'J6': (87.5, 46.0, 90, 'F'),
    'J1': (68.0, 57.6, 0, 'F'),
    'J7': (47.0, 16.0, 0, 'F'), 'J8': (53.0, 16.0, 0, 'F'),
    'BT1': (50.0, 47.0, 0, 'B'),
    'U2': (62.0, 44.0, 0, 'F'), 'U3': (51.0, 40.0, 0, 'F'), 'U4': (62.0, 14.0, 0, 'F'),
    'Q3': (50.0, 4.5, 0, 'F'), 'Q4': (50.0, 9.5, 0, 'F'),
    'D2': (38.0, 59.0, 0, 'F'), 'D3': (43.0, 59.0, 0, 'F'), 'R11': (38.0, 56.2, 0, 'F'), 'R12': (43.0, 56.2, 0, 'F'),
    'D7': (73.0, 24.0, 0, 'F'),
    'Q1': (12.5, 6.5, 0, 'F'), 'Q2': (13.0, 23.5, 0, 'F'), 'Q5': (68.0, 20.0, 0, 'F'),
    'SW1': (75.0, 6.0, 0, 'F'), 'SW2': (75.0, 12.0, 0, 'F'),
    'H1': (3.5, 3.5, 0, 'F'), 'H2': (96.5, 58.5, 0, 'F'), 'H3': (96.5, 3.5, 0, 'F'),
    'FID1': (10.0, 60.2, 0, 'F'), 'FID2': (96.5, 33.0, 0, 'F'), 'FID3': (30.0, 60.2, 0, 'F'),
}
# decoupling / key passives anchored to a specific IC pad: ref -> (ic, pad)
ANCHOR = {
    'C10': ('U5', '56'), 'C11': ('U5', '56'), 'C12': ('U5', '55'), 'C13': ('U5', '57'), 'C14': ('U5', '57'), 'D5': ('U5', '55'),
    'C30': ('U4', '1'), 'C32': ('U4', '1'), 'C31': ('U4', '16'),
    'C20': ('U1', '2'), 'C21': ('U1', '2'), 'C22': ('U1', '3'), 'R30': ('U1', '3'), 'R31': ('U1', '27'),
    'C43': ('U5', '97'), 'R50': ('U5', '97'), 'C44': ('U5', '116'), 'D8': ('U5', '116'),
    'C53': ('J3', '1'), 'C54': ('J3', '1'), 'D9': ('J3', '1'), 'C2': ('U2', '13'), 'C3': ('U2', '10'), 'C4': ('U2', '2'),
    'C7': ('U3', '1'), 'C8': ('U3', '5'), 'C70': ('J6', '4'), 'C71': ('J6', '4'), 'C1': ('J1', 'A4'), 'D4': ('J1', 'A4'),
    'F1': ('J1', 'A4'), 'D1': ('J1', 'A6'), 'R1': ('J1', 'A5'), 'R2': ('J1', 'B5'),
    'R70': ('U5', '60'), 'D10': ('J4', '1'), 'C60': ('U5', '60'), 'C61': ('J4', '1'),
    'C66': ('U5', '90'), 'R71': ('J5', '1'), 'D11': ('J5', '1'), 'C63': ('J5', '1'), 'C64': ('J5', '1'),
    'R60': ('J3', '2'), 'R61': ('J3', '3'), 'R62': ('J3', '7'), 'C50': ('J3', '2'), 'C51': ('J3', '3'), 'C52': ('J3', '7'),
    'R51': ('U5', '98'), 'R52': ('U5', '96'), 'R53': ('U5', '95'), 'R54': ('U5', '115'), 'R55': ('U5', '111'),
    'R40': ('Q1', '1'), 'R41': ('Q1', '1'), 'R42': ('Q2', '1'), 'R43': ('Q2', '1'), 'R44': ('Q5', '1'), 'R45': ('Q5', '1'), 'R46': ('D7', '2'),
    'R3': ('U2', '16'), 'R4': ('U2', '12'), 'R5': ('U2', '14'), 'R6': ('U2', '1'),
}


def parse_netlist(path):
    t = open(path).read()
    nets = {}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\n    \(net |\n  \)\n)', t, re.S):
        nets[m.group(1)] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2))
    return nets


def load_fp(fpid):
    lib, name = fpid.split(':')
    path = f'{ROOT}/lib/gpslogger.pretty' if lib == 'gpslogger' else f'/usr/share/kicad/footprints/{lib}.pretty'
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f'footprint not found: {fpid}')
    return fp


def P(x, y):
    return VECTOR2I(mm(x), mm(y))


def build(netlist_path):
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    nets = parse_netlist(netlist_path)
    netitems = {}
    for name in nets:
        if name.startswith('unconnected-'):
            continue
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netitems[name] = ni
    pin2net = {(r, p): n for n, nodes in nets.items() for r, p in nodes if n in netitems}
    fps = {}
    for ref, c in design.COMPS.items():
        fp = load_fp(c['fp'])
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        if c['dnp']:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(fp)
        fps[ref] = fp
        for pad in fp.Pads():
            n = pin2net.get((ref, pad.GetNumber()))
            if n is None and pad.GetNumber() == 'SH':
                n = 'GND'
            if n:
                pad.SetNet(netitems[n])
    return board, fps, netitems, pin2net


def place(board, fps, pin2net, nets):
    placed = {}   # ref -> rect (l,t,r,b) mm  (top side)

    def rect_of(fp, margin=0.5):
        b = fp.GetBoundingBox(False, False)       # excludes text
        return (ToMM(b.GetLeft()) - margin, ToMM(b.GetTop()) - margin, ToMM(b.GetRight()) + margin, ToMM(b.GetBottom()) + margin)

    for ref, (x, y, rot, side) in FIXED.items():
        fp = fps[ref]
        fp.SetPosition(P(x, y))
        if rot:
            fp.SetOrientationDegrees(rot)
        if side == 'B':
            fp.Flip(P(x, y), False)
        if side == 'F':
            placed[ref] = rect_of(fp, 0.3)
        else:   # bottom-side part: block top-side parts only over its mounting holes
            for pad in fp.Pads():
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    cx, cy, r = ToMM(pad.GetPosition().x), ToMM(pad.GetPosition().y), ToMM(pad.GetDrillSize().x) / 2 + 1.2
                    placed[f'{ref}_hole{len(placed)}'] = (cx - r, cy - r, cx + r, cy + r)

    def pad_pos(ref, pad):
        for p in fps[ref].Pads():
            if p.GetNumber() == pad:
                return ToMM(p.GetPosition().x), ToMM(p.GetPosition().y)
        raise KeyError((ref, pad))

    def target(ref):
        if ref in ANCHOR:
            return pad_pos(*ANCHOR[ref])
        pts = []
        for tier in (False, True):
            for pad in fps[ref].Pads():
                n = pin2net.get((ref, pad.GetNumber()))
                if n is None or (n in RAILS) != tier:
                    continue
                for r2, p2 in nets[n]:
                    if r2 != ref and r2 in placed:
                        pts.append(pad_pos(r2, p2))
            if pts:
                break
        if not pts:
            return (BW / 2, BH / 2)
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    def overlaps(r):
        return any(not (r[2] <= q[0] or r[0] >= q[2] or r[3] <= q[1] or r[1] >= q[3]) for q in placed.values())

    def inside(r):
        return r[0] >= 1.0 and r[1] >= 1.0 and r[2] <= BW - 1.0 and r[3] <= BH - 1.0

    order = [r for r in design.COMPS if r not in FIXED]
    order.sort(key=lambda r: (0 if r in ANCHOR else 1, 0 if r.startswith('C') else 1, r))
    keepouts = [(79.0, 0, 101, 36)]  # ESP module body region is already in `placed`; extra guard none
    for ref in order:
        fp = fps[ref]
        tx, ty = target(ref)
        best = None
        for ring in range(0, 60):
            cands = []
            for dx in range(-ring, ring + 1):
                for dy in range(-ring, ring + 1):
                    if max(abs(dx), abs(dy)) != ring:
                        continue
                    for rot in (0, 90):
                        cands.append((tx + dx * 0.5, ty + dy * 0.5, rot))
            for (x, y, rot) in cands:
                fp.SetPosition(P(x, y))
                fp.SetOrientationDegrees(rot)
                r = rect_of(fp)
                if inside(r) and not overlaps(r):
                    best = (x, y, rot, r)
                    break
            if best:
                break
        if not best:
            print('!! could not place', ref)
            continue
        fp.SetPosition(P(best[0], best[1]))
        fp.SetOrientationDegrees(best[2])
        placed[ref] = best[3]
    return placed


def outline(board):
    for (x1, y1, x2, y2) in ((0, 0, BW, 0), (BW, 0, BW, BH), (BW, BH, 0, BH), (0, BH, 0, 0)):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetStart(P(x1, y1))
        s.SetEnd(P(x2, y2))
        s.SetWidth(mm(0.1))
        board.Add(s)



def add_zone(board, netitems, net, layer, pts, priority=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(netitems[net])
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in pts:
        ol.Append(mm(x), mm(y))
    board.Add(z)
    return z


def rect(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def add_edge_keepout(board, w=0.45):
    ls = pcbnew.LSET()
    for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        ls.AddLayer(l)
    for r in (rect(0, 0, BW, w), rect(0, BH - w, BW, BH), rect(0, 0, w, BH), rect(BW - w, 0, BW, BH)):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        ol = z.Outline(); ol.NewOutline()
        for (x, y) in r:
            ol.Append(mm(x), mm(y))
        board.Add(z)


def add_planes(board, netitems):
    m = 0.25
    add_zone(board, netitems, 'GND', pcbnew.In1_Cu, rect(m, m, BW - m, BH - m), 0)
    add_zone(board, netitems, 'GND', pcbnew.In2_Cu, rect(m, m, 44, BH - m), 0)
    add_zone(board, netitems, '+3V3', pcbnew.In2_Cu, rect(44, m, BW - m, BH - m), 0)

def style_text(fps):
    for ref, fp in fps.items():
        fp.Value().SetVisible(False)
        big = ref[0] in 'UJBQS' or ref.startswith('TP')
        sz = mm(0.8 if big else 0.5)
        fp.Reference().SetTextSize(VECTOR2I(sz, sz))
        fp.Reference().SetTextThickness(mm(0.12 if big else 0.08))
        if not big:   # passives: designators live on the assembly layer, not the silkscreen
            fp.Reference().SetLayer(pcbnew.F_Fab if not fp.IsFlipped() else pcbnew.B_Fab)
        if ref.startswith(('H', 'FID')):
            fp.Reference().SetVisible(False)


def write_project(path):
    def cls(name, clr, w, via=0.6, drill=0.3):
        return {"name": name, "clearance": clr, "track_width": w, "via_diameter": via, "via_drill": drill, "diff_pair_width": 0.2,
                "diff_pair_gap": 0.2, "wire_width": 6, "bus_width": 12, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
                "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    pats = [("Power", n) for n in ('/VBUS', '/VBUS_RAW', '/SYS', '/BAT', '+3V3', '/VDD_EXT', '/VBAT_GATE')] + \
           [("VBAT", '/VBAT_MOD'), ("RF", '/RF_ANT_M'), ("RF", '/RF_ANT_C'), ("RF", '/GNSS_ANT_M'), ("RF", '/GNSS_ANT_X'), ("RF", '/GNSS_ANT_C'),
            ("USB", '/USB_DP'), ("USB", '/USB_DN')]
    pro = {"meta": {"filename": "gpslogger.kicad_pro", "version": 1},
           "board": {"design_settings": {"rules": {"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.45,
                                                    "min_through_hole_diameter": 0.2, "min_copper_edge_clearance": 0.3,
                                                    "min_hole_clearance": 0.25, "min_silk_clearance": 0.0},
            "rule_severities": {"silk_overlap": "ignore", "silk_over_copper": "ignore", "silk_edge_clearance": "warning", "lib_footprint_issues": "ignore", "text_height": "ignore", "lib_footprint_mismatch": "ignore", "footprint_type_mismatch": "ignore"}}},
           "net_settings": {"classes": [cls("Default", 0.127, 0.15, 0.5, 0.25), cls("Power", 0.2, 0.5), cls("VBAT", 0.2, 0.8), cls("RF", 0.2, 0.35),
                                        cls("USB", 0.127, 0.2, 0.5, 0.25)],
                            "meta": {"version": 3}, "net_colors": None, "netclass_assignments": None,
                            "netclass_patterns": [{"netclass": c, "pattern": p} for c, p in pats]},
           "schematic": {"drawing": {"default_line_thickness": 6.0}}, "sheets": [["", "Root"]]}
    json.dump(pro, open(path, 'w'), indent=2)


def write_libtables(fps):
    libs = sorted({c['fp'].split(':')[0] for c in design.COMPS.values()} - {'gpslogger'})
    t = '(fp_lib_table\n  (version 7)\n  (lib (name "gpslogger")(type "KiCad")(uri "${KIPRJMOD}/lib/gpslogger.pretty")(options "")(descr "Project footprints"))\n'
    for l in libs:
        t += f'  (lib (name "{l}")(type "KiCad")(uri "${{KICAD7_FOOTPRINT_DIR}}/{l}.pretty")(options "")(descr "KiCad stock"))\n'
    open(f'{ROOT}/fp-lib-table', 'w').write(t + ')\n')


def main():
    net = f'{ROOT}/fab/netlist.net'
    subprocess.check_call(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, f'{ROOT}/gpslogger.kicad_sch'])
    nets = parse_netlist(net)
    board, fps, netitems, pin2net = build(net)
    place(board, fps, pin2net, nets)
    outline(board)
    style_text(fps)
    import finish
    pass  # pre-route fanout disabled: Freerouting ignores net-less vias as obstacles
    write_project(f'{ROOT}/gpslogger.kicad_pro')
    write_libtables(fps)
    out = f'{ROOT}/fab/stage_place.kicad_pcb'
    board.Save(out)
    print('saved', out, 'footprints', len(fps))


if __name__ == '__main__':
    main()
