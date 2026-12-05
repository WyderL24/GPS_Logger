"""SIM7670E (SIM767XX family, 24x24mm 124-pad LCC+LGA) symbol + footprint generator.

Pin table source: SIMCom "SIM7672X Series Hardware Design V1.02", Table 4 / Table 7
(SIM767XX is footprint/pin-compatible with A7672X per SIMCom "A7672X & SIM767XX Compatible Design").
!! The FOOTPRINT PAD GEOMETRY below is a PLACEHOLDER.  Replace lib/gpslogger.pretty/SIM767XX_LGA124.kicad_mod
   with SIMCom's official "MOD_SIM767XX_124" reference package and re-run build.py.
"""
import os

FOOTPRINT_NAME = 'SIM767XX_LGA124'
PLACEHOLDER = True

GND_PINS = [2, 17, 18, 29, 39, 45, 46, 54, 58, 59, *range(61, 66), *range(69, 90), 91, 92, 94]
NC_PINS = [42, 43, 93, 99, *range(101, 111), 112, 113, *range(117, 125)]

# (pin, name, electrical type, side, order)  side: L / R
SIGNALS = [
    # --- left: host control / UART / GPIO
    (1, 'PWRKEY', 'input', 'L'), (16, 'RESET', 'input', 'L'), (6, 'USB_BOOT', 'input', 'L'),
    (9, 'MAIN_UART_TXD', 'output', 'L'), (10, 'MAIN_UART_RXD', 'input', 'L'),
    (8, 'MAIN_UART_RTS', 'input', 'L'), (7, 'MAIN_UART_CTS', 'output', 'L'),
    (3, 'MAIN_UART_DTR', 'input', 'L'), (4, 'MAIN_UART_RI', 'output', 'L'), (5, 'MAIN_UART_DCD', 'output', 'L'),
    (41, 'MAIN_UART_WAKEUP', 'input', 'L'),
    (66, 'STATUS', 'output', 'L'), (52, 'NETLIGHT', 'output', 'L'),
    (50, 'AUX_UART_TXD', 'output', 'L'), (49, 'AUX_UART_RXD', 'input', 'L'),
    (23, 'DEBUG_UART_TX', 'output', 'L'), (22, 'DEBUG_UART_RX', 'input', 'L'),
    (37, 'I2C_SDA', 'bidirectional', 'L'), (38, 'I2C_SCL', 'bidirectional', 'L'),
    (11, 'PCM_CLK', 'bidirectional', 'L'), (12, 'PCM_SYNC', 'bidirectional', 'L'),
    (13, 'PCM_DIN', 'input', 'L'), (14, 'PCM_DOUT', 'output', 'L'),
    (25, 'ADC1', 'input', 'L'), (51, 'ADC2', 'input', 'L'),
    (19, 'GPIO1', 'bidirectional', 'L'), (20, 'GPIO2', 'bidirectional', 'L'), (21, 'GPIO3', 'bidirectional', 'L'),
    (26, 'GPIO4', 'bidirectional', 'L'), (35, 'GPIO5', 'bidirectional', 'L'), (36, 'GPIO6', 'bidirectional', 'L'),
    (44, 'GPIO7', 'bidirectional', 'L'), (47, 'GPIO8', 'bidirectional', 'L'), (48, 'GPIO9', 'bidirectional', 'L'),
    (53, 'GPIO10', 'bidirectional', 'L'), (67, 'GPIO11', 'bidirectional', 'L'), (68, 'GPIO12', 'bidirectional', 'L'),
    # --- right: power / USB / SIM / RF / GNSS
    (55, 'VBAT', 'power_in', 'R'), (56, 'VBAT', 'power_in', 'R'), (57, 'VBAT', 'power_in', 'R'),
    (15, 'VDD_EXT', 'power_out', 'R'), (24, 'VBUS', 'input', 'R'),
    (27, 'USB_DP', 'bidirectional', 'R'), (28, 'USB_DN', 'bidirectional', 'R'),
    (30, 'SIM_VDD', 'power_out', 'R'), (31, 'SIM_DATA', 'bidirectional', 'R'), (32, 'SIM_CLK', 'output', 'R'),
    (33, 'SIM_RST', 'output', 'R'), (34, 'SIM_DET', 'bidirectional', 'R'),
    (60, 'RF_ANT', 'passive', 'R'), (90, 'GNSS_ANT', 'passive', 'R'),
    (97, 'GNSS_VDD', 'power_in', 'R'), (116, 'GNSS_VBKP', 'power_in', 'R'), (98, 'GNSS_PWRCTL', 'input', 'R'),
    (40, 'GNSS_VDD_EN', 'input', 'R'),
    (96, 'GNSS_RXD', 'input', 'R'), (95, 'GNSS_TXD', 'output', 'R'),
    (115, 'GNSS_DEBUG_TX', 'output', 'R'), (111, 'GNSS_DEBUG_RX', 'input', 'R'),
    (114, 'GNSS_RST_N', 'input', 'R'), (100, '1PPS', 'output', 'R'),
]
assert len({s[0] for s in SIGNALS} | set(GND_PINS) | set(NC_PINS)) == 124, 'pin table must cover 124 pads'


def symbol_text(footprint_ref):
    L = [s for s in SIGNALS if s[3] == 'L']
    R = [s for s in SIGNALS if s[3] == 'R']
    n = max(len(L), len(R))
    h = (n + 1) * 2.54
    w = 22.86
    top = h / 2
    out = ['(kicad_symbol_lib (version 20220914) (generator gpslogger_gen)',
           '  (symbol "SIM7670E" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
           f'    (property "Reference" "U" (at 0 {top + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'    (property "Value" "SIM7670E" (at 0 {-top - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'    (property "Footprint" "{footprint_ref}" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '    (property "Datasheet" "https://www.simcom.com/product/SIM7670X.html" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '    (property "ki_description" "SIMCom LTE Cat-1 + GNSS module, 124-pad LCC+LGA 24x24mm (SIM767XX family)" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '    (symbol "SIM7670E_0_1"',
           f'      (rectangle (start {-w:.2f} {top:.2f}) (end {w:.2f} {-top:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
           '    (symbol "SIM7670E_1_1"']
    for side, lst, x, ang in (('L', L, -w - 5.08, 0), ('R', R, w + 5.08, 180)):
        for i, (pin, name, et) in enumerate((p[0], p[1], p[2]) for p in lst):
            y = top - 2.54 * (i + 1)
            out.append(f'      (pin {et} line (at {x:.2f} {y:.2f} {ang}) (length 5.08) (name "{name}" (effects (font (size 1.016 1.016)))) (number "{pin}" (effects (font (size 1.016 1.016)))))')
    for p in GND_PINS:
        out.append(f'      (pin power_in line (at 0 {-top - 2.54:.2f} 90) (length 0) hide (name "GND" (effects (font (size 1.27 1.27)))) (number "{p}" (effects (font (size 1.27 1.27)))))')
    for p in NC_PINS:
        out.append(f'      (pin no_connect line (at 0 {-top - 2.54:.2f} 90) (length 0) hide (name "NC" (effects (font (size 1.27 1.27)))) (number "{p}" (effects (font (size 1.27 1.27)))))')
    out += ['    )', '  )', ')']
    return '\n'.join(out) + '\n'


def pad_table():
    """Return {pin: (x, y, w, h, shape)} in mm, footprint-local coordinates (y down). PLACEHOLDER GEOMETRY."""
    pads = {}
    pitch, span = 1.2, 9.6
    for i in range(17):
        pads[1 + i] = (-11.65, -span + i * pitch, 1.7, 0.7)           # left, top->bottom
        pads[18 + i] = (-span + i * pitch, 11.65, 0.7, 1.7)           # bottom, left->right
        pads[35 + i] = (11.65, span - i * pitch, 1.7, 0.7)            # right, bottom->top
        pads[52 + i] = (span - i * pitch, -11.65, 0.7, 1.7)           # top, right->left
    for k, p in enumerate(range(69, 89)):                            # central 4x5 ground array
        pads[p] = (-3 + 2 * (k % 4), -4 + 2 * (k // 4), 1.6, 1.6)
    ip, ir = 1.6, 8.0
    for i in range(9):
        pads[89 + i] = (-ir, -6.4 + i * ip, 0.8, 0.8)
        pads[98 + i] = (-6.4 + i * ip, ir, 0.8, 0.8)
        pads[107 + i] = (ir, 6.4 - i * ip, 0.8, 0.8)
        pads[116 + i] = (6.4 - i * ip, -ir, 0.8, 0.8)
    assert sorted(pads) == list(range(1, 125))
    return pads


def footprint_text():
    L = [f'(footprint "{FOOTPRINT_NAME}" (version 20221018) (generator gpslogger_gen) (layer "F.Cu")',
         '  (descr "SIM767XX (SIM7670E/A7672E) 24x24 LCC+LGA 124 pad. *** PAD GEOMETRY IS A PLACEHOLDER - REPLACE WITH SIMCOM OFFICIAL PACKAGE ***")',
         '  (tags "SIMCom SIM7670 A7672 LTE module placeholder")', '  (attr smd)',
         '  (fp_text reference "REF**" (at 0 -14) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
         f'  (fp_text value "{FOOTPRINT_NAME}" (at 0 14) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))',
         '  (fp_rect (start -12 -12) (end 12 12) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS"))',
         '  (fp_rect (start -13 -13) (end 13 13) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))',
         '  (fp_circle (center -13.6 -9.6) (end -13.3 -9.6) (stroke (width 0.2) (type solid)) (fill solid) (layer "F.SilkS"))']
    if PLACEHOLDER:
        L.append('  (fp_text user "PLACEHOLDER PADS" (at 0 0) (layer "Cmts.User") (effects (font (size 1.5 1.5) (thickness 0.2))))')
    for p, (x, y, w, h) in pad_table().items():
        L.append(f'  (pad "{p}" smd rect (at {x:.3f} {y:.3f}) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask"))')
    L.append(')')
    return '\n'.join(L) + '\n'


def write_all(root):
    os.makedirs(f'{root}/lib/gpslogger.pretty', exist_ok=True)
    open(f'{root}/lib/gpslogger.kicad_sym', 'w').write(symbol_text(f'gpslogger:{FOOTPRINT_NAME}'))
    open(f'{root}/lib/gpslogger.pretty/{FOOTPRINT_NAME}.kicad_mod', 'w').write(footprint_text())
