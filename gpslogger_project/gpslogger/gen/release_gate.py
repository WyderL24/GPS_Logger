"""Refuses to bless the board for fabrication while blockers remain."""
import re, sys, os
root = os.path.join(os.path.dirname(__file__), '..')
bad = []
fp = open(f'{root}/lib/gpslogger.pretty/SIM767XX_LGA124.kicad_mod').read()
if 'PLACEHOLDER' in fp: bad.append('modem footprint is a placeholder')
rpt = open(f'{root}/fab/drc_final.rpt').read()
n = len(re.findall(r'^\[(?:unconnected_items|clearance|shorting_items|copper_edge_clearance|hole_clearance|via_diameter)\]', rpt, re.M))
if n: bad.append(f'{n} blocking DRC reports')
print('RELEASE BLOCKED:' if bad else 'release gate passed', *bad, sep='\n - ')
sys.exit(1 if bad else 0)
