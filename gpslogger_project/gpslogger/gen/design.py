"""GPS logger circuit definition (single source of truth for schematic + PCB)."""
import kicad_lib
from kicad_lib import Sheet
import modem_parts as MP

kicad_lib.POWER_NETS.update({'GND', '+3V3'})

R0402, C0402 = 'Resistor_SMD:R_0402_1005Metric', 'Capacitor_SMD:C_0402_1005Metric'
C0603, C0805 = 'Capacitor_SMD:C_0603_1608Metric', 'Capacitor_SMD:C_0805_2012Metric'
LED0603, SOT23, SOT236 = 'LED_SMD:LED_0603_1608Metric', 'Package_TO_SOT_SMD:SOT-23', 'Package_TO_SOT_SMD:SOT-23-6'
TP = 'TestPoint:TestPoint_Pad_D1.5mm'
MODFP = f'gpslogger:{MP.FOOTPRINT_NAME}'
MODLIB = '/home/claude/gpslogger/lib/gpslogger.kicad_sym'

S = Sheet('GPS Logger - ESP32-S3 + SIM7670E', paper='A2')
COMPS = {}   # ref -> dict(lib_id, value, fp, nets{pin:net}, dnp, mpn)


def comp(ref, lib_id, value, fp, x, y, nets, dnp=False, mpn='', lib_path=None, **kw):
    nets = {str(k): v for k, v in nets.items()}
    S.place(ref, lib_id, value, fp, x, y, nets, extra={'MPN': mpn} if mpn else None, dnp=dnp, lib_path=lib_path, **kw)
    COMPS[ref] = dict(lib_id=lib_id, value=value, fp=fp, nets=nets, dnp=dnp, mpn=mpn)


def R(ref, val, top, bot, x, y, dnp=False):
    comp(ref, 'Device:R', val, R0402, x, y, {1: top, 2: bot}, dnp=dnp, tshift=(2.5, 0))


def C(ref, val, top, bot, x, y, fp=None, dnp=False):
    fp = fp or (C0805 if val in ('10uF', '22uF') else C0603 if val in ('1uF', '2.2uF', '4.7uF') else C0402)
    comp(ref, 'Device:C', val, fp, x, y, {1: top, 2: bot}, dnp=dnp, tshift=(2.5, 0))


def LED(ref, color, k, a, x, y):
    comp(ref, 'Device:LED', color, LED0603, x, y, {1: k, 2: a}, tshift=(0, 4))


def tp(ref, net, x, y):
    comp(ref, 'Connector:TestPoint', net, TP, x, y, {1: net}, tshift=(2.5, 0))


def row(prefix_fn, items, x0, y0, step):
    for i, it in enumerate(items):
        prefix_fn(*it, x0 + i * step, y0)


# =====================================================================================
# 1. USB-C input, protection
# =====================================================================================
S.text('1. USB-C INPUT / ESD', 20, 20)
comp('J1', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C (HRO TYPE-C-31-M-12)', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 60, 70,
     {'A4': 'VBUS_RAW', 'A9': 'VBUS_RAW', 'B4': 'VBUS_RAW', 'B9': 'VBUS_RAW', 'A1': 'GND', 'A12': 'GND', 'B1': 'GND', 'B12': 'GND', 'S1': 'GND',
      'A5': 'CC1', 'B5': 'CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DN', 'B7': 'USB_DN', 'A8': 'NC', 'B8': 'NC'}, tshift=(-4, -18))
R('R1', '5.1k', 'CC1', 'GND', 20, 60)
R('R2', '5.1k', 'CC2', 'GND', 30, 60)
comp('F1', 'Device:Polyfuse', 'PTC 0.75A 1206', 'Fuse:Fuse_1206_3216Metric', 100, 45, {1: 'VBUS_RAW', 2: 'VBUS'}, tshift=(2.5, 0))
comp('D1', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', SOT236, 105, 80,
     {1: 'USB_DP', 6: 'USB_DP', 3: 'USB_DN', 4: 'USB_DN', 2: 'GND', 5: 'VBUS_RAW'}, mpn='USBLC6-2SC6', tshift=(-6, -9))
comp('D4', 'Device:D_Zener', 'SMAJ5.0A (VBUS TVS)', 'Diode_SMD:D_SMA', 120, 60, {1: 'VBUS', 2: 'GND'}, mpn='SMAJ5.0A', tshift=(0, 5))
C('C1', '10uF', 'VBUS', 'GND', 135, 60)

# =====================================================================================
# 2. Battery charger / power path  (BQ24074, USB500 default, 0.8A fast charge)
# =====================================================================================
S.text('2. LI-ION CHARGER + POWER PATH (BQ24074)', 160, 20)
comp('U2', 'Battery_Management:BQ24074RGT', 'BQ24074RGT', 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm', 210, 70,
     {13: 'VBUS', 10: 'SYS', 2: 'BAT', 4: 'GND', 5: 'CHG_EN2', 6: 'CHG_EN1', 1: 'TS', 12: 'ILIM', 14: 'TMR', 15: 'NC', 16: 'ISET',
      7: 'PGOOD_N', 9: 'CHG_N', 8: 'GND'}, mpn='BQ24074RGTR', tshift=(-8, -22))
R('R3', '1.13k 1%', 'ISET', 'GND', 245, 45)      # ICHG = 890/1.13k = 0.79 A
R('R4', '1.62k 1%', 'ILIM', 'GND', 255, 45)      # ILIM mode: 1610/1.62k = 1.0 A (unused in default USB500 mode, must be present)
R('R5', '49.9k 1%', 'TMR', 'GND', 265, 45)       # safety timer ~6.65 h
R('R6', '10k 1%', 'TS', 'GND', 275, 45)          # fixed 10k = NTC at 25C (no pack thermistor)
R('R7', '47k', 'SYS', 'CHG_EN1', 245, 80)        # EN1=1,EN2=0 -> USB500
R('R8', '10k', 'CHG_EN2', 'GND', 255, 80)
R('R9', '1k', 'CHG_EN1_MCU', 'CHG_EN1', 265, 80)
R('R10', '1k', 'CHG_EN2_MCU', 'CHG_EN2', 275, 80)
R('R11', '1k', 'SYS', 'CHG_LED_A', 290, 45)
LED('D2', 'red CHG', 'CHG_N', 'CHG_LED_A', 290, 60)
R('R12', '1k', 'SYS', 'PG_LED_A', 305, 45)
LED('D3', 'green PGOOD', 'PGOOD_N', 'PG_LED_A', 305, 60)
C('C2', '1uF', 'VBUS', 'GND', 160, 50)
C('C3', '10uF', 'SYS', 'GND', 172, 50)
C('C4', '4.7uF', 'BAT', 'GND', 184, 50)

# =====================================================================================
# 3. Battery, modem load switch, rails
# =====================================================================================
S.text('3. BATTERY / MODEM POWER SWITCH / 3V3 LDO', 20, 120)
comp('BT1', 'Device:Battery_Cell', '18650 holder (Keystone 1042)', 'Battery:BatteryHolder_Keystone_1042_1x18650', 40, 155,
     {1: 'BAT', 2: 'GND'}, tshift=(3, 0))
comp('Q3', 'Device:Q_PMOS_GSD', 'AO3401A (modem VBAT switch)', SOT23, 100, 150, {1: 'VBAT_GATE', 2: 'BAT', 3: 'VBAT_MOD'}, mpn='AO3401A', tshift=(5, 0))
comp('Q4', 'Device:Q_NMOS_GSD', '2N7002', SOT23, 100, 185, {1: 'MOD_PWR_EN', 2: 'GND', 3: 'VBAT_GATE'}, mpn='2N7002', tshift=(5, 0))
R('R13', '100k', 'BAT', 'VBAT_GATE', 125, 150)
R('R14', '100k', 'MOD_PWR_EN', 'GND', 125, 185)
comp('D5', 'Device:D_Zener', 'SMAJ5.0A (VBAT TVS)', 'Diode_SMD:D_SMA', 150, 165, {1: 'VBAT_MOD', 2: 'GND'}, mpn='SMAJ5.0A', tshift=(0, 5))
comp('C10', 'Device:C_Polarized', '100uF 6.3V polymer', 'Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D', 170, 165, {1: 'VBAT_MOD', 2: 'GND'}, tshift=(2.5, 0))
C('C11', '1uF', 'VBAT_MOD', 'GND', 185, 165)
C('C12', '100nF', 'VBAT_MOD', 'GND', 195, 165)
C('C13', '33pF', 'VBAT_MOD', 'GND', 205, 165)
C('C14', '10pF', 'VBAT_MOD', 'GND', 215, 165)
R('R15', '100k', 'BAT', 'VBAT_SENSE', 235, 150)
R('R16', '100k', 'VBAT_SENSE', 'GND', 235, 175)
C('C5', '100nF', 'VBAT_SENSE', 'GND', 247, 175)
R('R17', '100k', 'VBUS', 'VBUS_SENSE', 265, 150)
R('R18', '100k', 'VBUS_SENSE', 'GND', 265, 175)
C('C6', '100nF', 'VBUS_SENSE', 'GND', 277, 175)
comp('U3', 'Regulator_Linear:TLV75733PDBV', 'TLV75733PDBV (3.3V 1A)', 'Package_TO_SOT_SMD:SOT-23-5', 310, 160,
     {1: 'SYS', 3: 'SYS', 2: 'GND', 5: '+3V3'}, mpn='TLV75733PDBVR', tshift=(-8, -10))
C('C7', '1uF', 'SYS', 'GND', 295, 185)
C('C8', '10uF', '+3V3', 'GND', 335, 185)

# =====================================================================================
# 4. ESP32-S3
# =====================================================================================
S.text('4. ESP32-S3-WROOM-1 + USER IO', 360, 20)
comp('U1', 'RF_Module:ESP32-S3-WROOM-1', 'ESP32-S3-WROOM-1-N16R2', 'RF_Module:ESP32-S3-WROOM-1', 430, 85,
     {2: '+3V3', 1: 'GND', 40: 'GND', 41: 'GND', 3: 'EN', 27: 'BOOT', 39: 'VBAT_SENSE', 38: 'VBUS_SENSE', 4: 'LED_USER',
      5: 'MOD_PWRKEY', 6: 'MOD_RESET', 7: 'MOD_PWR_EN', 12: 'I2C_SDA', 17: 'I2C_SCL', 19: 'CHG_EN1_MCU', 20: 'CHG_EN2_MCU',
      8: 'MOD_STATUS_3V3', 9: 'MOD_DTR_3V3', 10: 'ESP_TX', 11: 'ESP_RX', 13: 'USB_DN', 14: 'USB_DP', 23: 'SD_DET',
      31: 'SD_CMD', 32: 'SD_CLK', 33: 'SD_D0', 34: 'SD_D1', 35: 'SD_D2', 24: 'SD_D3', 36: 'UART0_RX', 37: 'UART0_TX',
      15: 'NC', 16: 'NC', 18: 'NC', 21: 'NC', 22: 'NC', 25: 'NC', 26: 'NC', 28: 'NC', 29: 'NC', 30: 'NC'},
     mpn='ESP32-S3-WROOM-1-N16R2 (or N16R8)', tshift=(-14, -32))
C('C20', '10uF', '+3V3', 'GND', 500, 40)
C('C21', '100nF', '+3V3', 'GND', 512, 40)
R('R30', '10k', '+3V3', 'EN', 524, 40)
C('C22', '1uF', 'EN', 'GND', 536, 40)
R('R31', '10k', '+3V3', 'BOOT', 548, 40)
comp('SW1', 'Switch:SW_Push', 'RESET (EN)', 'Button_Switch_SMD:SW_SPST_B3U-1000P', 510, 70, {1: 'EN', 2: 'GND'}, tshift=(0, 4))
comp('SW2', 'Switch:SW_Push', 'BOOT (IO0)', 'Button_Switch_SMD:SW_SPST_B3U-1000P', 540, 70, {1: 'BOOT', 2: 'GND'}, tshift=(0, 4))
comp('J7', 'Connector_Generic:Conn_01x06', 'UART0 / PROG (3V3 GND TX RX EN IO0)', 'Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical', 510, 100,
     {1: '+3V3', 2: 'GND', 3: 'UART0_TX', 4: 'UART0_RX', 5: 'EN', 6: 'BOOT'}, tshift=(5, 0))
comp('J8', 'Connector_Generic:Conn_01x04', 'I2C EXPANSION (3V3 GND SDA SCL)', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical', 545, 100,
     {1: '+3V3', 2: 'GND', 3: 'I2C_SDA', 4: 'I2C_SCL'}, tshift=(5, 0))
R('R32', '4.7k', '+3V3', 'I2C_SDA', 510, 125)
R('R33', '4.7k', '+3V3', 'I2C_SCL', 522, 125)
R('R34', '1k', 'LED_USER', 'LED_USER_A', 534, 125)
LED('D6', 'green USER', 'GND', 'LED_USER_A', 546, 125)

# =====================================================================================
# 5. SIM7670E modem, level shifting, GNSS, RF, SIM
# =====================================================================================
S.text('5. SIM7670E LTE CAT-1 + GNSS', 20, 215)
modem_nets = {1: 'MOD_PWRKEY_N', 16: 'MOD_RESET_N', 6: 'MOD_USB_BOOT', 9: 'MOD_TXD', 10: 'MOD_RXD', 8: 'NC', 7: 'NC', 3: 'MOD_DTR',
              4: 'NC', 5: 'NC', 41: 'NC', 66: 'MOD_STATUS', 52: 'MOD_NETLIGHT', 50: 'AUX_TXD', 49: 'AUX_RXD', 23: 'MOD_DBG_TX', 22: 'MOD_DBG_RX',
              37: 'NC', 38: 'NC', 11: 'NC', 12: 'NC', 13: 'NC', 14: 'NC', 25: 'NC', 51: 'NC', 19: 'NC', 20: 'GNSS_EN_RAW', 21: 'NC', 26: 'NC',
              35: 'NC', 36: 'NC', 44: 'NC', 47: 'NC', 48: 'NC', 53: 'NC', 67: 'NC', 68: 'NC',
              55: 'VBAT_MOD', 56: 'VBAT_MOD', 57: 'VBAT_MOD', 15: 'VDD_EXT', 24: 'MOD_VBUS', 27: 'MOD_USB_DP', 28: 'MOD_USB_DN',
              30: 'SIM_VDD', 31: 'MSIM_DATA', 32: 'MSIM_CLK', 33: 'MSIM_RST', 34: 'NC', 60: 'RF_ANT_M', 90: 'GNSS_ANT_M',
              97: 'GNSS_VDD', 116: 'GNSS_BKP', 98: 'GNSS_PWRCTL', 40: 'NC', 96: 'GNSS_RXD', 95: 'GNSS_TXD',
              115: 'GNSS_DBG_TX_M', 111: 'GNSS_DBG_RX_M', 114: 'NC', 100: 'GNSS_1PPS'}
comp('U5', 'gpslogger:SIM7670E', 'SIM7670E', MODFP, 120, 330, modem_nets, lib_path=MODLIB, mpn='SIM7670E-LASE', tshift=(-10, -52))

comp('U4', 'Logic_LevelTranslator:SN74AVC4T245PW', 'SN74AVC4T245PW (1V8<->3V3 UART)', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm', 300, 245,
     {1: 'VDD_EXT', 16: '+3V3', 2: 'VDD_EXT', 3: 'GND', 15: 'GND', 14: 'GND', 8: 'GND', 9: 'GND',
      4: 'MOD_TXD', 13: 'ESP_RX', 5: 'MOD_STATUS', 12: 'MOD_STATUS_3V3', 6: 'MOD_RXD', 11: 'ESP_TX', 7: 'MOD_DTR', 10: 'MOD_DTR_3V3'},
     mpn='SN74AVC4T245PWR', tshift=(-14, -14))
C('C30', '100nF', 'VDD_EXT', 'GND', 275, 225)
C('C31', '100nF', '+3V3', 'GND', 287, 225)
C('C32', '1uF', 'VDD_EXT', 'GND', 299, 225)
R('R47', '100k', 'MOD_DTR_3V3', 'GND', 330, 225)
R('R48', '100k', '+3V3', 'ESP_TX', 342, 225)

comp('Q1', 'Transistor_BJT:MMBT3904', 'MMBT3904 (PWRKEY)', SOT23, 300, 290, {1: 'PWRKEY_B', 2: 'GND', 3: 'MOD_PWRKEY_N'}, mpn='MMBT3904', tshift=(5, 0))
R('R40', '1k', 'MOD_PWRKEY', 'PWRKEY_B', 330, 285)
R('R41', '100k', 'PWRKEY_B', 'GND', 342, 285)
comp('Q2', 'Transistor_BJT:MMBT3904', 'MMBT3904 (RESET)', SOT23, 300, 325, {1: 'RESET_B', 2: 'GND', 3: 'MOD_RESET_N'}, mpn='MMBT3904', tshift=(5, 0))
R('R42', '1k', 'MOD_RESET', 'RESET_B', 330, 320)
R('R43', '100k', 'RESET_B', 'GND', 342, 320)
comp('Q5', 'Transistor_BJT:MMBT3904', 'MMBT3904 (NETLIGHT)', SOT23, 300, 360, {1: 'NET_B', 2: 'GND', 3: 'NET_LED_K'}, mpn='MMBT3904', tshift=(5, 0))
R('R44', '4.7k', 'MOD_NETLIGHT', 'NET_B', 330, 355)
R('R45', '47k', 'NET_B', 'GND', 342, 355)
R('R46', '2.2k', 'VBAT_MOD', 'NET_LED_A', 356, 355)
LED('D7', 'green NET', 'NET_LED_K', 'NET_LED_A', 370, 355)

# --- GNSS (non-standalone reference design, SIMCom HW design fig.25)
R('R50', '0R', 'VDD_EXT', 'GNSS_VDD', 395, 225)
C('C43', '2.2uF', 'GNSS_VDD', 'GND', 407, 225)
comp('D8', 'Device:D_Schottky', 'BAT54 (3V3->GNSS_VBKP)', 'Diode_SMD:D_SOD-323', 425, 225, {1: 'GNSS_BKP', 2: '+3V3'}, mpn='BAT54WS', tshift=(0, 5))
C('C44', '2.2uF', 'GNSS_BKP', 'GND', 441, 225)
R('R51', '10k', 'GNSS_EN_RAW', 'GNSS_PWRCTL', 453, 225)
R('R52', '1k', 'AUX_TXD', 'GNSS_RXD', 465, 225)
R('R53', '1k', 'AUX_RXD', 'GNSS_TXD', 477, 225)
R('R54', '100R', 'GNSS_DBG_TX_M', 'GNSS_DBG_TX', 489, 225)
R('R55', '100R', 'GNSS_DBG_RX_M', 'GNSS_DBG_RX', 501, 225)

# --- RF (main LTE + GNSS), pi networks + ESD, u.FL
UFL = 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical'
R('R70', '0R', 'RF_ANT_M', 'RF_ANT_C', 395, 290)
C('C60', '2.7pF', 'RF_ANT_M', 'GND', 407, 300, dnp=True)
C('C61', '2.7pF', 'RF_ANT_C', 'GND', 419, 300, dnp=True)
comp('D10', 'Device:D_TVS', 'ESD 0.05pF', 'Diode_SMD:D_0402_1005Metric', 435, 290, {1: 'RF_ANT_C', 2: 'GND'}, tshift=(0, 5))
comp('J4', 'Connector:Conn_Coaxial', 'U.FL LTE', UFL, 465, 290, {1: 'RF_ANT_C', 2: 'GND'}, tshift=(4, 0))
C('C66', '100pF', 'GNSS_ANT_M', 'GNSS_ANT_X', 395, 335)
R('R71', '0R', 'GNSS_ANT_X', 'GNSS_ANT_C', 407, 335)
C('C63', '2.7pF', 'GNSS_ANT_X', 'GND', 419, 345, dnp=True)
C('C64', '2.7pF', 'GNSS_ANT_C', 'GND', 431, 345, dnp=True)
comp('D11', 'Device:D_TVS', 'ESD 0.05pF', 'Diode_SMD:D_0402_1005Metric', 447, 335, {1: 'GNSS_ANT_C', 2: 'GND'}, tshift=(0, 5))
comp('J5', 'Connector:Conn_Coaxial', 'U.FL GNSS', UFL, 480, 335, {1: 'GNSS_ANT_C', 2: 'GND'}, tshift=(4, 0))
R('R72', '10R', '+3V3', 'GNSS_BIAS', 395, 375, dnp=True)
comp('L1', 'Device:L', '47nH (active-ant bias)', 'Inductor_SMD:L_0402_1005Metric', 395, 395, {1: 'GNSS_BIAS', 2: 'GNSS_ANT_C'}, dnp=True, tshift=(2.5, 0))
C('C67', '100nF', 'GNSS_BIAS', 'GND', 410, 385, dnp=True)

# --- SIM (micro-SIM) with ESD and filter
S.text('6. SIM / TF', 520, 215)
comp('J3', 'Connector:SIM_Card', 'micro-SIM (JAE SF53S006)', 'Connector_Card:microSIM_JAE_SF53S006VCBR2000', 540, 260,
     {1: 'SIM_VDD', 2: 'SIM_RST', 3: 'SIM_CLK', 5: 'GND', 6: 'NC', 7: 'SIM_DATA'}, tshift=(-8, -12))
R('R60', '22R', 'MSIM_RST', 'SIM_RST', 480, 255)
R('R61', '22R', 'MSIM_CLK', 'SIM_CLK', 492, 255)
R('R62', '22R', 'MSIM_DATA', 'SIM_DATA', 504, 255)
C('C50', '33pF', 'SIM_RST', 'GND', 480, 280)
C('C51', '33pF', 'SIM_CLK', 'GND', 492, 280)
C('C52', '33pF', 'SIM_DATA', 'GND', 504, 280)
C('C53', '100nF', 'SIM_VDD', 'GND', 516, 280)
C('C54', '1uF', 'SIM_VDD', 'GND', 528, 280)
comp('D9', 'Power_Protection:SRV05-4', 'SRV05-4 (SIM ESD)', SOT236, 560, 300, {1: 'SIM_VDD', 3: 'SIM_RST', 4: 'SIM_CLK', 6: 'SIM_DATA', 2: 'GND', 5: 'NC'},
     mpn='SRV05-4', tshift=(-6, -9))

# --- TF / microSD
comp('J6', 'Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'microSD (Hirose DM3AT)', 'Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5', 560, 350,
     {1: 'SD_D2', 2: 'SD_D3', 3: 'SD_CMD', 4: '+3V3', 5: 'SD_CLK', 6: 'GND', 7: 'SD_D0', 8: 'SD_D1', 9: 'SD_DET', 10: 'GND', 11: 'GND'},
     mpn='DM3AT-SF-PEJM5', tshift=(-12, -18))
for i, n in enumerate(['SD_CMD', 'SD_D0', 'SD_D1', 'SD_D2', 'SD_D3', 'SD_DET']):
    R(f'R{80 + i}', '10k', '+3V3', n, 470 + i * 12, 345)
C('C70', '10uF', '+3V3', 'GND', 470, 375)
C('C71', '100nF', '+3V3', 'GND', 482, 375)

# --- test points
S.text('7. TEST POINTS / MECHANICAL', 20, 420 - 30)
for i, (n) in enumerate(['+3V3', 'GND', 'VDD_EXT', 'SYS', 'BAT', 'VBAT_MOD', 'VBUS', 'GND']):
    tp(f'TP{i + 1}', n, 30 + i * 12, 395)
for i, n in enumerate(['MOD_USB_BOOT', 'MOD_VBUS', 'MOD_USB_DP', 'MOD_USB_DN', 'MOD_DBG_TX', 'MOD_DBG_RX', 'GNSS_RXD', 'GNSS_TXD',
                       'GNSS_DBG_TX', 'GNSS_DBG_RX', 'GNSS_1PPS']):
    tp(f'TP{9 + i}', n, 30 + i * 12, 410)
for i in range(3):
    comp(f'H{i + 1}', 'Mechanical:MountingHole', 'M2.5', 'MountingHole:MountingHole_2.7mm_M2.5', 160 + i * 20, 395, {})
for i in range(3):
    comp(f'FID{i + 1}', 'Mechanical:Fiducial', 'Fiducial', 'Fiducial:Fiducial_1mm_Mask2mm', 160 + i * 20, 410, {})

# --- power flags (only where a power_in pin has no power_out driver)
for i, n in enumerate(['GND', 'VBUS', 'VBAT_MOD', 'GNSS_BKP', 'BAT']):
    S.flag(300 + i * 20, 400, n)
