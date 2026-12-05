import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
import modem_parts as MP
fp = f'{ROOT}/lib/gpslogger.pretty/{MP.FOOTPRINT_NAME}.kicad_mod'
keep = os.path.exists(fp) and 'PLACEHOLDER' not in open(fp).read()
MP.write_all(ROOT) if not keep else open(f'{ROOT}/lib/gpslogger.kicad_sym', 'w').write(MP.symbol_text(f'gpslogger:{MP.FOOTPRINT_NAME}'))
import design
design.S.write(f'{ROOT}/gpslogger.kicad_sch')
open(f'{ROOT}/sym-lib-table', 'w').write('(sym_lib_table\n  (version 7)\n  (lib (name "gpslogger")(type "KiCad")(uri "${KIPRJMOD}/lib/gpslogger.kicad_sym")(options "")(descr "Project parts"))\n)\n')
open(f'{ROOT}/fp-lib-table', 'w').write('(fp_lib_table\n  (version 7)\n  (lib (name "gpslogger")(type "KiCad")(uri "${KIPRJMOD}/lib/gpslogger.pretty")(options "")(descr "Project footprints"))\n)\n')
print('components:', len(design.COMPS), 'placeholder footprint:', not keep)
