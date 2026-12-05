import re,sys,collections
t=open(sys.argv[1]).read()
nets={}
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]*)"\)(.*?)(?=\n    \(net |\n  \)\n)',t,re.S):
    nets[m.group(1)]=re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',m.group(2))
print('nets',len(nets))
for k in ['GND','+3V3','/VBUS','/SYS','/BAT','/VBAT_MOD','/VDD_EXT','/VBUS_RAW']:
    n=nets.get(k,[]); print(k,len(n),collections.Counter(r for r,_ in n).most_common(6))
print('--- single-pin (non-unconnected) nets:')
for k,v in nets.items():
    if not k.startswith('unconnected') and len(v)<2: print(k,v)
print('U5 GND pins:',len([1 for r,p in nets['GND'] if r=='U5']))
