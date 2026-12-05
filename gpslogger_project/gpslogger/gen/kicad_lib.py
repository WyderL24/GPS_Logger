"""Minimal helpers: read stock KiCad symbols (resolving `extends`) and write a KiCad 7 schematic."""
import re, uuid

SYMDIR = '/usr/share/kicad/symbols'
PROJECT = 'gpslogger'
POWER_NETS = set()


def uid():
    return str(uuid.uuid4())


def _block(t, i):
    d = 0
    j = i
    while True:
        c = t[j]
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return t[i:j + 1]
        j += 1


_cache = {}


def _libtext(lib, path=None):
    p = path or f'{SYMDIR}/{lib}.kicad_sym'
    if p not in _cache:
        _cache[p] = open(p).read()
    return _cache[p]


def _props(block):
    return {m.group(1): _block(block, m.start()) for m in re.finditer(r'\(property "([^"]+)" "', block)}


def symbol_text(lib, name, path=None):
    """Flattened symbol text (no `extends`), still named `name`."""
    t = _libtext(lib, path)
    b = _block(t, t.index(f'(symbol "{name}"'))
    m = re.search(r'\(extends "([^"]+)"\)', b)
    if not m:
        return b
    parent = symbol_text(lib, m.group(1), path)
    pb = _props(parent)
    for k, v in _props(b).items():
        if k in pb:
            parent = parent.replace(pb[k], v)
    parent = parent.replace(f'(symbol "{m.group(1)}"', f'(symbol "{name}"', 1)
    parent = re.sub(r'\(symbol "' + re.escape(m.group(1)) + r'_(\d+_\d+)"', f'(symbol "{name}_\\1"', parent)
    return parent


def pins_of(text):
    pins = []
    for m in re.finditer(r'\(pin (\w+) (\w+)\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s+\(length ([\d.]+)\)(\s+hide)?\s+\(name "([^"]*)".*?\(number "([^"]*)"', text, re.S):
        pins.append(dict(etype=m.group(1), x=float(m.group(3)), y=float(m.group(4)), ang=int(m.group(5)),
                         hide=bool(m.group(7)), name=m.group(8), num=m.group(9)))
    return pins


# outward direction (sheet coords, y down) for a given lib pin angle
OUT = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}


def f(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


class Sheet:
    def __init__(self, title, paper='A2'):
        self.title, self.paper = title, paper
        self.root = uid()
        self.libsyms, self.libpins, self.items, self.refs = {}, {}, [], {}
        self._n = 0

    def need(self, lib_id, path=None):
        if lib_id not in self.libsyms:
            lib, name = lib_id.split(':')
            txt = symbol_text(lib, name, path)
            self.libpins[lib_id] = pins_of(txt)
            self.libsyms[lib_id] = txt.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        return self.libpins[lib_id]

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

    def label(self, net, x, y, out):
        ang, just = {(1, 0): (0, 'left'), (-1, 0): (180, 'right'), (0, -1): (90, 'left'), (0, 1): (270, 'left')}[out]
        self.items.append(f'(label "{net}" (at {f(x)} {f(y)} {ang}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{uid()}"))')

    def noconnect(self, x, y):
        self.items.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid()}"))')

    @staticmethod
    def _prop(name, val, x, y, hide=False, just=None):
        j = f' (justify {just})' if just else ''
        return f'(property "{name}" "{val}" (at {f(x)} {f(y)} 0) (effects (font (size 1.27 1.27)){j}{" hide" if hide else ""}))'

    def _instance(self, lib_id, ref, value, fp, x, y, pins, power, dnp, extra=None, show=True, tshift=(3, 0)):
        props = [self._prop('Reference', ref, x + tshift[0], y - 1.27 + tshift[1], hide=power or not show, just='left'),
                 self._prop('Value', value, x + tshift[0], y + 1.27 + tshift[1], hide=power, just='left'),
                 self._prop('Footprint', fp, x, y, hide=True), self._prop('Datasheet', '~', x, y, hide=True)]
        for k, v in (extra or {}).items():
            props.append(self._prop(k, v, x, y, hide=True))
        pinl = ''.join(f'(pin "{n}" (uuid "{uid()}"))' for n in sorted({p["num"] for p in pins}))
        flag = 'no' if power else 'yes'
        self.items.append(f'(symbol (lib_id "{lib_id}") (at {f(x)} {f(y)} 0) (unit 1) (in_bom {flag}) (on_board {flag}) '
                          f'(dnp {"yes" if dnp else "no"}) (uuid "{uid()}") ' + ' '.join(props) + f' {pinl}'
                          f'(instances (project "{PROJECT}" (path "/{self.root}" (reference "{ref}") (unit 1)))))')

    def place(self, ref, lib_id, value, fp, x, y, nets, extra=None, dnp=False, show=True, lib_path=None, tshift=(3, 0)):
        pins = self.need(lib_id, lib_path)
        self._instance(lib_id, ref, value, fp, x, y, pins, False, dnp, extra, show, tshift)
        self.refs[ref] = (lib_id, value)
        for n, net in (nets or {}).items():
            cands = [p for p in pins if p['num'] == str(n)]
            if not cands:
                raise KeyError(f'{ref}: symbol {lib_id} has no pin {n}')
            for p in cands:
                self._stub(p, x, y, net)

    def _power_sym(self, net, x, y):
        sym = 'power:GND' if net == 'GND' else ('power:+3V3' if net == '+3V3' else 'power:+5V')
        pins = self.need(sym)
        self._n += 1
        ref = f'#PWR{self._n:04d}'
        self._instance(sym, ref, net, '', x, y, pins, True, False)

    def _stub(self, p, x, y, net):
        px, py = x + p['x'], y - p['y']
        o = OUT[p['ang']]
        ex, ey = px + 2.54 * o[0], py + 2.54 * o[1]
        if net == 'NC':
            self.noconnect(px, py)
            return
        self.wire(px, py, ex, ey)
        if net in POWER_NETS:
            self._power_sym(net, ex, ey)
        else:
            self.label(net, ex, ey, o)

    def flag(self, x, y, net):
        pins = self.need('power:PWR_FLAG')
        self._n += 1
        self._instance('power:PWR_FLAG', f'#FLG{self._n:04d}', 'PWR_FLAG', '', x, y, pins, True, False)
        self.wire(x, y, x, y - 2.54)
        if net in POWER_NETS:
            self._power_sym(net, x, y - 2.54)
        else:
            self.label(net, x, y - 2.54, (0, -1))

    def text(self, s, x, y, size=2.5):
        self.items.append(f'(text "{s}" (at {f(x)} {f(y)} 0) (effects (font (size {size} {size}) bold) (justify left bottom)) (uuid "{uid()}"))')

    def write(self, path):
        body = '\n  '.join(self.items)
        libs = '\n    '.join(self.libsyms.values())
        open(path, 'w').write(f'''(kicad_sch (version 20230121) (generator eeschema)
  (uuid "{self.root}")
  (paper "{self.paper}")
  (title_block (title "{self.title}") (rev "0.1") (comment 1 "Generated by gen/build.py - edit the generator, not this file"))
  (lib_symbols
    {libs}
  )
  {body}
  (sheet_instances (path "/" (page "1")))
)
''')
