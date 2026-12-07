# Known issues (updated after the "fix all unrouted" pass)

**Status: routing complete, board still a DRAFT.** Final DRC (`fab/drc_final.rpt`): **0 unconnected pads, 0 clearance / hole / keep-out / shorting errors**; 2 silkscreen-edge warnings (ESP32 module outline overhangs the right edge by design). `python3 gen/release_gate.py` still blocks release because of item 1.

## 1. Module footprint is a PLACEHOLDER (blocking)
`lib/gpslogger.pretty/SIM767XX_LGA124.kicad_mod` pad geometry is not SIMCom's. Replace it with the official package (keep pads 1-124) and run `gen/run_all.sh`. Everything near U5 (RF, GNSS, UART, SIM) will re-route and must be re-reviewed. Pinout came from the SIM7672X/SIM767XX hardware design; confirm against the SIM7670E datasheet.

## 2. Design rules tightened to JLC 4-layer capability
Clearance 0.127 mm, default track 0.15 mm, vias 0.5/0.25 (stitching/fan-out vias 0.6/0.3 or 0.45/0.2). Confirm your fab's 4-layer capability and quote; RF class keeps 0.2 mm clearance.

## 3. Layout notes to review
* MOD_RESET is long (~140 mm, runs around the right edge). Fine for a slow reset line; shorten by moving Q2 or reassigning GPIO if desired.
* Some GND pads are tied to the planes by pour + stub vias (fan-out via 0.45/0.2 in tight spots). U5 pad 18 (placeholder footprint) had no fan-out via but is pour-connected.
* RF traces (target ~0.35 mm for 50 ohm over the 0.21 mm prepreg), USB pair, and power widths were not hand-reviewed. No length matching/impedance verification done.
* Battery holder polarity (pad 1 = +) vs Keystone 1042 datasheet; 4-layer stackup / impedance control with the fab.

## 4. Not done
* ERC was not run (KiCad 7 CLI has none) - only netlist consistency checks. Run ERC in KiCad.
* No LCSC/supplier part numbers (BOM column says so). Gerbers/drill/pick-and-place in `out/` are DRAFT.
