# Known issues (auto-generated from the last DRC run)

Board is a DRAFT. Do not fabricate until every item below is closed and `python3 gen/release_gate.py` passes.

## 1. Module footprint is a PLACEHOLDER (blocking)

`lib/gpslogger.pretty/SIM767XX_LGA124.kicad_mod` pad geometry is NOT SIMCom's. Replace with the official package, then run `gen/run_all.sh`. All routing near U5 (RF, GNSS, UART, SIM) must be re-done/reviewed.

## 2. DRC: 18 reports ({'silk_edge_clearance': 4, 'isolated_copper': 2, 'unconnected_items': 12})

* Unconnected signal/power nets: 1
  * (8.5525 mm, 3.0500 mm): Pad 1 [/MOD_PWRKEY] of R40 on F.Cu / (93.3800 mm, 8.2500 mm): Pad 5 [/MOD_PWRKEY] of U1 on F.Cu
* GND pour fragments (pads with no room for a fan-out via, i.e. NOT tied to the ground planes): 11 -- open the PCB, press B to refill, and drag a via next to each flagged pad; ratsnest lines show which.

## 3. Not yet verified

* Charger ground pins (U2 4/8/17) and level-shifter grounds were confirmed to have vias in the last run; re-check after any re-route.
* RF traces (target ~0.35 mm for 50 ohm over the 0.21 mm prepreg), USB pair, power trace widths: not hand-reviewed.
* Battery holder polarity (pad 1 = +) vs Keystone 1042 datasheet; 4-layer stackup/impedance with the fab.
* No LCSC/supplier part numbers assigned (BOM column says so).
* ERC was not run (KiCad 7 CLI has none); netlist consistency checks only. Open the schematic in KiCad and run ERC.
