# GPS Logger - ESP32-S3 + SIM7670E (KiCad 7)   **STATUS: fully routed, DRC clean - still DRAFT (placeholder modem footprint)**

See `docs/KNOWN_ISSUES.md` first. `python3 gen/release_gate.py` must pass before ordering.

## Design
* 100 x 62 mm, 4 layers: F.Cu signal+GND pour / In1 GND / In2 GND / B.Cu signal+GND pour. 18650 holder (Keystone 1042) on the back.
* ESP32-S3-WROOM-1 (N16R2 or N16R8; GPIO26-37 left free of use), antenna overhangs the right edge (board stops at the antenna keep-out line).
* SIM7670E (SIM767XX family) on UART1 via SN74AVC4T245 level shifter (modem 1.8 V <-> ESP 3.3 V): TXD/RXD/STATUS/DTR. PWRKEY/RESET driven by NPNs. Modem VBAT through a P-FET switch (GPIO7), cut-off default = OFF.
* GNSS: SIMCom non-standalone reference design (VDD_EXT -> GNSS_VDD, 3V3 via Schottky -> GNSS_VBKP, AUX UART). Passive antenna default; DNP bias-tee parts for active antennas.
* Power: USB-C 5 V -> PTC -> BQ24074 (USB500 default, ~0.79 A charge, ~6.7 h timer; EN1/EN2 on GPIO11/12). SYS -> TLV75733 3V3. Battery directly feeds the modem VBAT (3.4-4.2 V), so the pack should be a protected cell.
* micro-SIM (JAE SF53S006, no card-detect), microSD (Hirose DM3AT, 4-bit SDMMC), 19 test points, UART0/prog header, I2C header.

### ESP32-S3 GPIO map
IO17/18 modem TX/RX - IO15 STATUS - IO16 DTR - IO5 PWRKEY - IO6 RESET - IO7 VBAT switch - IO1 VBAT sense (1/2) - IO2 VBUS sense (1/2)
IO11/12 charger EN1/EN2 - IO4 user LED - IO8/9 I2C - IO19/20 USB - IO38/39/40/41/42/47 SD CMD/CLK/D0/D1/D2/D3 - IO21 SD detect - TXD0/RXD0 header.

## Regenerate
`gen/run_all.sh` (needs KiCad 7 python/cli, Freerouting 1.9 jar + non-headless JRE + xvfb). Edit `gen/design.py` (circuit), `gen/build_pcb.py` (placement), never the generated `.kicad_*` files.
To use SIMCom's real module footprint: overwrite `lib/gpslogger.pretty/SIM767XX_LGA124.kicad_mod` (keep pad numbers 1-124) and re-run.

## Outputs (`out/`) are DRAFT: gerbers, drill, BOM (no supplier numbers), pick-and-place, schematic PDF, renders.
