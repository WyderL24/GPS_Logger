"""Routing copy (2-layer, GND left to pours) and post-route finishing (GND pours, stitching vias, fill)."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm, ToMM
import build_pcb as B

def make_route_copy(src, dst_pcb, dst_dsn):
    b = pcbnew.LoadBoard(src)
    gnd = b.GetNetsByName()['GND'].GetNetCode()
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() == gnd:
                p.SetNetCode(0)
    for t in b.GetTracks():
        if t.GetNetCode() == gnd: t.SetNetCode(0)
    for ref, nums in (('U2', ('4', '8', '17')), ('U4', ('3', '9'))):
        ni = pcbnew.NETINFO_ITEM(b, f'GND_{ref}'); b.Add(ni)
        for fp in b.GetFootprints():
            if fp.GetReference() == ref:
                for p in fp.Pads():
                    if p.GetNumber() in nums: p.SetNet(ni)
    b.SetCopperLayerCount(2)
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    for r in (B.rect(0, 0, B.BW, .45), B.rect(0, B.BH - .45, B.BW, B.BH), B.rect(0, 0, .45, B.BH), B.rect(B.BW - .45, 0, B.BW, B.BH)):
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline()
        for (x, y) in r: o.Append(mm(x), mm(y))
        b.Add(z)
    b.Save(dst_pcb)
    b2 = pcbnew.LoadBoard(dst_pcb)
    pcbnew.ExportSpecctraDSN(b2, dst_dsn)

def keepout_zones(board):
    zs = [z for z in board.Zones() if z.GetIsRuleArea()]
    for fp in board.GetFootprints():
        zs += [z for z in fp.Zones() if z.GetIsRuleArea()]
    return zs

SHAPE = lambda i, l: i.GetEffectiveShape(l)

def free_for_via(board, pos, dia, net, items, clr, kos, drill=0.3):
    if any(k.GetDoNotAllowVias() and k.Outline().Collide(pos, mm(0.4)) for k in kos): return False
    if not (mm(0.7) < pos.x < mm(B.BW - 0.7) and mm(0.7) < pos.y < mm(B.BH - 0.7)): return False
    v = pcbnew.PCB_VIA(board); v.SetPosition(pos); v.SetWidth(dia); v.SetDrill(mm(drill)); v.SetNet(net)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    vs = v.GetEffectiveShape(pcbnew.F_Cu)
    bb = v.GetBoundingBox(); bb.Inflate(mm(0.7))
    for it in items:
        if not bb.Intersects(it.GetBoundingBox()): continue
        holey = (it.GetDrillSize().x > 0) if it.GetClass() == 'PAD' else (it.GetClass() == 'PCB_VIA')
        c = mm(1.0) if (it.GetClass() == 'PAD' and it.GetNetCode() == 0) else (mm(0.45) if holey else clr)
        if it.GetNetCode() == net.GetNetCode() and not holey: continue
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if it.IsOnLayer(layer) and SHAPE(it, layer).Collide(vs, c): return False
    return True

def track_free(board, a, b, layer, net, items, clr, kos):
    t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(mm(0.25)); t.SetLayer(layer); t.SetNet(net)
    ts = t.GetEffectiveShape(layer)
    bb = t.GetBoundingBox(); bb.Inflate(mm(0.7))
    mid = VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2)
    if any(k.GetDoNotAllowTracks() and (k.Outline().Collide(mid, mm(0.2)) or k.Outline().Collide(b, mm(0.2))) for k in kos): return False
    for it in items:
        if it.GetNetCode() == net.GetNetCode() or not it.IsOnLayer(layer) or not bb.Intersects(it.GetBoundingBox()): continue
        if SHAPE(it, layer).Collide(ts, mm(1.0) if (it.GetClass() == 'PAD' and it.GetNetCode() == 0) else clr): return False
    return True


def add_via(board, items, pos, net, dia=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(board); v.SetPosition(pos); v.SetWidth(mm(dia)); v.SetDrill(mm(drill)); v.SetNet(net)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); board.Add(v); items.append(v)
    return v


def _anchors(it):
    c = it.GetClass()
    if c == 'PCB_TRACK': return [it.GetStart(), it.GetEnd()]
    return [it.GetPosition()]


def repair_nets(board, kos):
    """Join split components of non-GND nets with short straight/L stubs on F.Cu/B.Cu where clearance allows."""
    import itertools
    fixed = 0
    for nm, ni in list(board.GetNetsByName().items()):
        name = str(nm)
        if name in ('', 'GND') or name.startswith('unconnected'): continue
        code = ni.GetNetCode()
        its = [t for t in board.GetTracks() if t.GetNetCode() == code] + [p for fp in board.GetFootprints() for p in fp.Pads() if p.GetNetCode() == code]
        if len(its) < 2: continue
        par = list(range(len(its)))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i, j in itertools.combinations(range(len(its)), 2):
            a, b = its[i], its[j]
            if not a.GetBoundingBox().Intersects(b.GetBoundingBox()): continue
            for l in (pcbnew.F_Cu, pcbnew.B_Cu):
                if a.IsOnLayer(l) and b.IsOnLayer(l) and a.GetEffectiveShape(l).Collide(b.GetEffectiveShape(l), 0): par[find(i)] = find(j); break
            else:
                if a.GetClass() == 'PCB_VIA' or b.GetClass() == 'PCB_VIA':
                    pass
        # vias bridge layers
        comps = {}
        for i in range(len(its)): comps.setdefault(find(i), []).append(i)
        guard = 0
        allitems = list(board.GetTracks()) + [p for fp in board.GetFootprints() for p in fp.Pads()]
        while len(comps) > 1 and guard < 6:
            guard += 1
            keys = list(comps); best = None
            for ka, kb in itertools.combinations(keys, 2):
                for ia in comps[ka]:
                    for ib in comps[kb]:
                        for pa in _anchors(its[ia]):
                            for pb in _anchors(its[ib]):
                                d = math.hypot(pa.x - pb.x, pa.y - pb.y)
                                if best is None or d < best[0]: best = (d, ka, kb, pa, pb, its[ia], its[ib])
            if best is None or best[0] > mm(6): break
            d, ka, kb, pa, pb, ia_, ib_ = best
            w = mm(0.2)
            done = False
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                if not (ia_.IsOnLayer(layer) and ib_.IsOnLayer(layer)): continue
                for corner in (None, VECTOR2I(pa.x, pb.y), VECTOR2I(pb.x, pa.y)):
                    pts = [pa, pb] if corner is None else [pa, corner, pb]
                    if all(track_free(board, s, e, layer, ni, allitems, mm(0.2), kos) for s, e in zip(pts, pts[1:])):
                        for s, e in zip(pts, pts[1:]):
                            t = pcbnew.PCB_TRACK(board); t.SetStart(s); t.SetEnd(e); t.SetWidth(w); t.SetLayer(layer); t.SetNet(ni); board.Add(t); allitems.append(t)
                        done = True; fixed += 1; break
                if done: break
            if not done: print('repair failed:', name, round(pcbnew.ToMM(d), 2), 'mm'); break
            comps[ka] += comps.pop(kb)
    return fixed

import math


def fanout(board, gnd, items, kos):
    import math
    nfan = nfail = 0
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
            layer = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            if any(t.GetNetCode() == gnd.GetNetCode() and t.GetClass() in ('PCB_TRACK', 'PCB_VIA') and t.GetBoundingBox().Intersects(p.GetBoundingBox())
                   and t.IsOnLayer(layer) and t.GetEffectiveShape(layer).Collide(p.GetEffectiveShape(layer), 0) for t in board.GetTracks()):
                continue
            c = p.GetPosition(); sz = p.GetSize()
            big = min(sz.x, sz.y) >= mm(1.6)
            cands = [(0, 0, 0.6, 0.3)] if big else []
            for dia, dr in ((0.6, 0.3), (0.45, 0.2)):
                for r in (0.85, 1.1, 1.4, 1.8, 2.3, 3.0):
                    for k in range(16):
                        a = k * math.pi / 8; cands.append((r * math.cos(a), r * math.sin(a), dia, dr))
            # points along nearby GND stubs (the pad's own cluster)
            for t in board.GetTracks():
                if t.GetClass() == 'PCB_TRACK' and t.GetNetCode() == gnd.GetNetCode() and t.GetLayer() == layer and t.GetBoundingBox().Intersects(p.GetBoundingBox()):
                    s, e = t.GetStart(), t.GetEnd(); L = max(1, int(math.hypot(e.x - s.x, e.y - s.y) / mm(0.4)))
                    for i in range(L + 1):
                        cands.insert(0, ((s.x + (e.x - s.x) * i / L - c.x) / 1e6, (s.y + (e.y - s.y) * i / L - c.y) / 1e6, 0.45, 0.2))
            done = False
            for dx, dy, dia, dr in cands:
                pos = VECTOR2I(c.x + mm(dx), c.y + mm(dy))
                if not free_for_via(board, pos, mm(dia), gnd, items, mm(0.2), kos, dr): continue
                if abs(dx) + abs(dy) > 0.01 and not track_free(board, c, pos, layer, gnd, items, mm(0.2), kos): continue
                add_via(board, items, pos, gnd, dia, dr)
                if abs(dx) + abs(dy) > 0.01:
                    t = pcbnew.PCB_TRACK(board); t.SetStart(c); t.SetEnd(pos); t.SetWidth(mm(0.25)); t.SetLayer(layer); t.SetNet(gnd)
                    board.Add(t); items.append(t)
                nfan += 1; done = True; break
            if not done:   # fallback: stub to the nearest existing GND via, then try a small via
                gv = sorted([v for v in board.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetCode() == gnd.GetNetCode()],
                            key=lambda v: math.hypot(v.GetPosition().x - c.x, v.GetPosition().y - c.y))[:12]
                for v in gv:
                    q = v.GetPosition()
                    if math.hypot(q.x - c.x, q.y - c.y) > mm(7): break
                    for corner in (None, VECTOR2I(c.x, q.y), VECTOR2I(q.x, c.y)):
                        pts = [c, q] if corner is None else [c, corner, q]
                        if all(track_free(board, s, e, layer, gnd, items, mm(0.2), kos) for s, e in zip(pts, pts[1:])):
                            for s, e in zip(pts, pts[1:]):
                                t = pcbnew.PCB_TRACK(board); t.SetStart(s); t.SetEnd(e); t.SetWidth(mm(0.25)); t.SetLayer(layer); t.SetNet(gnd)
                                board.Add(t); items.append(t)
                            done = True; break
                    if done: break
            if not done: nfail += 1; print('no fanout room:', fp.GetReference(), p.GetNumber())
    return nfan, nfail


def prefanout(board):
    gnd = board.GetNetsByName()['GND']
    kos = keepout_zones(board)
    items = list(board.GetTracks()) + [p for fp in board.GetFootprints() for p in fp.Pads()]
    n = fanout(board, gnd, items, kos)
    print('pre-route GND fanout (vias, failed):', n)


def finish(board):
    gnd = board.GetNetsByName()['GND']
    m = 0.25
    kos_pre = keepout_zones(board)
    print('repairs:', repair_nets(board, kos_pre))
    # SMD pads: solid connection to pours (tiny pads cannot host thermal spokes)
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD: p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu):
        z = B.add_zone(board, {'GND': gnd}, 'GND', layer, B.rect(m, m, B.BW - m, B.BH - m), 0)
        outer = layer in (pcbnew.F_Cu, pcbnew.B_Cu)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if outer else pcbnew.ZONE_CONNECTION_FULL)
        z.SetThermalReliefGap(mm(0.2)); z.SetThermalReliefSpokeWidth(mm(0.3))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS if outer else pcbnew.ISLAND_REMOVAL_MODE_NEVER)
        z.SetMinIslandArea(int(3e12))
    B.add_edge_keepout(board)
    kos = keepout_zones(board)
    items = list(board.GetTracks()) + [p for fp in board.GetFootprints() for p in fp.Pads()]
    nfan, nfail = fanout(board, gnd, items, kos)
    # 2) stitching grid
    nv, step, y = 0, 2.5, 1.5
    while y < B.BH - 1.0:
        x = 1.5
        while x < B.BW - 1.0:
            pos = VECTOR2I(mm(x), mm(y))
            if free_for_via(board, pos, mm(0.6), gnd, items, mm(0.2), kos):
                add_via(board, items, pos, gnd); nv += 1
            x += step
        y += step
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    print('fanout vias', nfan, 'failed', nfail)
    return nv
