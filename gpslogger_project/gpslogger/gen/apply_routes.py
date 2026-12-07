"""Apply a Freerouting .ses file to a KiCad 7 board via the pcbnew API (ImportSpecctraSES needs a GUI frame)."""
import re, sys
import pcbnew
from pcbnew import VECTOR2I, FromMM as mm

LAYERS = {'F.Cu': pcbnew.F_Cu, 'In1.Cu': pcbnew.In1_Cu, 'In2.Cu': pcbnew.In2_Cu, 'B.Cu': pcbnew.B_Cu}

def sexpr_blocks(t, key):
    for m in re.finditer(r'\(' + key + r'\b', t):
        d, j = 0, m.start()
        while True:
            c = t[j]
            if c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            j += 1
        yield t[m.start():j + 1]

def apply(board, ses_path):
    t = open(ses_path).read()
    res = float(re.search(r'\(routes\s+\(resolution um (\d+)', t).group(1)) if '(routes' in t and re.search(r'\(routes\s+\(resolution um (\d+)', t) else 10.0
    unit = 1.0 / (res * 1000.0)       # mm per unit
    t = t[t.index('(network_out'):]
    nets = {n.GetNetname(): n for n in board.GetNetsByName().values()}
    nt = nv = 0
    for nb in sexpr_blocks(t, 'net'):
        name = re.match(r'\(net\s+"?([^"\s)]+)"?', nb).group(1)
        name = 'GND' if name.startswith('GND_') else name
        ni = nets.get(name)
        if ni is None:
            print('unknown net', name); continue
        for wb in sexpr_blocks(nb, 'wire'):
            m = re.search(r'\(path\s+(\S+)\s+(\d+)\s+([-\d.\s]+)\)', wb)
            if not m: continue
            layer, w = LAYERS[m.group(1)], int(m.group(2)) * unit
            v = [float(x) for x in m.group(3).split()]
            pts = [(v[i] * unit, -v[i + 1] * unit) for i in range(0, len(v), 2)]
            for a, b in zip(pts, pts[1:]):
                if a == b: continue
                tr = pcbnew.PCB_TRACK(board)
                tr.SetStart(VECTOR2I(mm(a[0]), mm(a[1]))); tr.SetEnd(VECTOR2I(mm(b[0]), mm(b[1])))
                tr.SetWidth(mm(w)); tr.SetLayer(layer); tr.SetNet(ni); board.Add(tr); nt += 1
        for vb in sexpr_blocks(nb, 'via'):
            m = re.match(r'\(via\s+"?Via\[[^\]]*\]_(\d+):(\d+)_um"?\s+([-\d.]+)\s+([-\d.]+)', vb)
            if not m: print('via?', vb[:60]); continue
            _p = VECTOR2I(mm(float(m.group(3)) * unit), mm(-float(m.group(4)) * unit))
            if any(t.GetClass() == 'PCB_VIA' and abs(t.GetPosition().x - _p.x) < 2000 and abs(t.GetPosition().y - _p.y) < 2000 for t in board.GetTracks()): continue
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(VECTOR2I(mm(float(m.group(3)) * unit), mm(-float(m.group(4)) * unit)))
            via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetWidth(mm(int(m.group(1)) / 1000)); via.SetDrill(mm(int(m.group(2)) / 1000))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(ni); board.Add(via); nv += 1
    return nt, nv

if __name__ == '__main__':
    b = pcbnew.LoadBoard(sys.argv[1])
    print('segments, vias:', apply(b, sys.argv[2]))
    import finish
    print('stitch vias:', finish.finish(b))
    print('unconnected:', b.GetConnectivity().GetUnconnectedCount(False))
    b.Save(sys.argv[3])
