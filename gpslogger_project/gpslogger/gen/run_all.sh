#!/bin/bash
# Full regeneration: schematic -> placement -> 2-layer routing copy -> Freerouting -> import + GND pours/stitching -> DRC
set -e
cd "$(dirname "$0")/.."
python3 gen/build_sch.py
python3 gen/build_pcb.py
cp fab/stage_place.kicad_pcb gpslogger.kicad_pcb
python3 -c "import sys; sys.path.insert(0,'gen'); import finish; finish.make_route_copy('gpslogger.kicad_pcb','fab/route2l.kicad_pcb','fab/route.dsn')"
rm -f fab/route.ses
xvfb-run -a java -Djava.awt.headless=false -jar ${FREEROUTING_JAR:-/opt/fr/fr.jar} -de fab/route.dsn -do fab/route.ses -mp ${PASSES:-40} > fab/fr.log 2>&1 || true
python3 gen/apply_routes.py gpslogger.kicad_pcb fab/route.ses fab/stage_routed.kicad_pcb
python3 gen/drc.py fab/stage_routed.kicad_pcb fab/drc.rpt
python3 gen/drc_summary.py fab/drc.rpt
