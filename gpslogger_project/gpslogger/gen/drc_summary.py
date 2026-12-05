import re,collections,sys
t=open(sys.argv[1]).read()
blocks=re.split(r'\n(?=\[)',t)
c=collections.Counter()
SHOW=set(sys.argv[2].split(',')) if len(sys.argv)>2 else {'unconnected_items','clearance','copper_edge_clearance','items_not_allowed','hole_clearance','solder_mask_bridge','drill_out_of_range','shorting_items','starved_thermal','track_dangling','via_dangling','courtyards_overlap','annular_width'}
for b in blocks:
    m=re.match(r'\[(\w+)\]: (.*)',b)
    if not m: continue
    c[m.group(1)]+=1
    if m.group(1) in SHOW:
        lines=[l.strip() for l in b.split('\n')[1:] if l.strip()]
        print(m.group(1),'|',' | '.join(l[:90] for l in lines[:4]))
print(dict(c))
