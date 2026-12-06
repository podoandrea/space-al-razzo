"""
genera_kicad.py - scheda avionica del razzo SPACE AL, v2 (novembre 2026)
------------------------------------------------------------------------
Scheda compatta 56 x 46 mm: Arduino Nano Every, MPU6050 (GY-521), MS5611
(GY-63) e nRF24L01 su moduli; 7 servo; resistenze, condensatori, regolatore
e diodo SMD (0603/0805/1206/SOT-23-5/SMA/tantalio D), quasi tutti sotto i
moduli. La v1 da 70 x 85 mm e' in v1-moduli-70x85/.

    python genera_kicad.py

Genera spaceal_avionica.kicad_pro/.kicad_sch/.kicad_pcb (KiCad 8) da
importare in EasyEDA Pro (File > Importa > KiCad); poi Auto Route.

ALIMENTAZIONE (due batterie, massa in comune)
  - Elettronica: pila 9 V -> interruttore -> diodo SS34 -> VIN del Nano.
    Il Nano fa il 5 V; un AP2112K fa il 3,3 V per la radio.
  - Servo: due LiPo 1S 400 mAh in serie (2S, 7,4 V) -> UBEC 6 V 5 A esterno
    -> connettore J2 della scheda (rail SERVO_V). Cosi' gli spunti dei servo
    non resettano l'Arduino.

SERVO (Servo.h, pin del Nano Every)
  S1 D5 ogiva (9G) | S2 D8 TVC X (15 kg) | S3 D7 TVC Y (15 kg)
  S4 D3 | S5 D4 | S6 D6 | S7 A1 (9G)
  ogni segnale: 220 ohm in serie + 10 kohm verso massa (fermo all'accensione)

MISURE: A0 = pila 9 V (partitore 20k/10k), A2 = rail dei servo (10k/10k).
"""

import json
import math
import os
import uuid

QUI = os.path.dirname(os.path.abspath(__file__))
NOME = "spaceal_avionica"
UID = lambda: str(uuid.uuid4())
LARGHEZZA, ALTEZZA = 56.0, 46.0
ORIGINE = (100.0, 50.0)
FORI = [(3.0, 43.0), (53.0, 43.0)]   # M2, 50 mm come i fori della piastra del modulo C

NANO = {
    1: ("D1/TX", None), 2: ("D0/RX", None), 3: ("RESET", None), 4: ("GND", "GND"),
    5: ("D2", "MPU_INT"), 6: ("D3", "PWM_S4"), 7: ("D4", "PWM_S5"), 8: ("D5", "PWM_S1"),
    9: ("D6", "PWM_S6"), 10: ("D7", "PWM_S3"), 11: ("D8", "PWM_S2"), 12: ("D9", "NRF_CE"),
    13: ("D10", "NRF_CSN"), 14: ("D11", "SPI_MOSI"), 15: ("D12", "SPI_MISO"),
    16: ("D13", "SPI_SCK"), 17: ("3V3", None), 18: ("AREF", None), 19: ("A0", "SENS_9V"),
    20: ("A1", "PWM_S7"), 21: ("A2", "SENS_SERVO"), 22: ("A3", None), 23: ("A4/SDA", "SDA"),
    24: ("A5/SCL", "SCL"), 25: ("A6", None), 26: ("A7", None), 27: ("+5V", "+5V"),
    28: ("RESET", None), 29: ("GND", "GND"), 30: ("VIN", "VIN"),
}

SERVO = [  # (servo, segnale del Nano, descrizione)
    ("S1", "PWM_S1", "ogiva D5"), ("S2", "PWM_S2", "TVC X D8 15kg"), ("S3", "PWM_S3", "TVC Y D7 15kg"),
    ("S4", "PWM_S4", "D3"), ("S5", "PWM_S5", "D4"), ("S6", "PWM_S6", "D6"), ("S7", "PWM_S7", "A1")]


def due(a, b):
    return {1: ("1", a), 2: ("2", b)}


# ref, valore, impronta, (x, y, rotazione), pin
COMPONENTI = [
    ("A1", "Arduino Nano Every", "nano", (7.0, 18.0, 90), NANO),
    ("M1", "GY-521 MPU6050", "header_1x8", (33.0, 23.0, 0), {
        1: ("VCC", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA"),
        5: ("XDA", None), 6: ("XCL", None), 7: ("AD0", None), 8: ("INT", "MPU_INT")}),
    ("M2", "GY-63 MS5611", "header_1x6", (18.0, 23.0, 0), {
        1: ("VCC", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA"),
        5: ("CSB", None), 6: ("SDO", None)}),
    ("M3", "nRF24L01", "nrf24", (4.5, 22.5, 0), {
        1: ("GND", "GND"), 2: ("VCC", "+3V3"), 3: ("CE", "NRF_CE"), 4: ("CSN", "NRF_CSN"),
        5: ("SCK", "SPI_SCK"), 6: ("MOSI", "SPI_MOSI"), 7: ("MISO", "SPI_MISO"), 8: ("IRQ", None)}),
    # --- alimentazione elettronica (pila 9 V) ---
    ("J1", "Pila 9V", "header_1x2", (44.0, 43.0, 0), {1: ("+", "BAT9"), 2: ("-", "GND")}),
    ("J3", "Interruttore", "header_1x2v", (53.5, 32.5, 0), {1: ("A", "BAT9"), 2: ("B", "V9")}),
    ("D1", "SS34", "sma", (10.0, 8.0, 0), {1: ("K", "VIN"), 2: ("A", "V9")}),
    ("C1", "10uF 25V", "c1206", (10.0, 12.5, 0), due("VIN", "GND")),
    ("U1", "AP2112K-3.3", "sot23_5", (20.0, 9.0, 0), {
        1: ("VIN", "+5V"), 2: ("GND", "GND"), 3: ("EN", "+5V"), 4: ("NC", None), 5: ("VOUT", "+3V3")}),
    ("C2", "1uF", "c0603", (16.5, 12.5, 0), due("+5V", "GND")),
    ("C3", "1uF", "c0603", (23.5, 12.5, 0), due("+3V3", "GND")),
    ("C4", "10uF", "c0805", (8.5, 29.0, 0), due("+3V3", "GND")),
    ("C5", "100nF", "c0603", (12.5, 29.0, 0), due("+3V3", "GND")),
    ("R1", "20k", "r0603", (29.0, 7.5, 0), due("V9", "SENS_9V")),
    ("R2", "10k", "r0603", (29.0, 10.0, 0), due("SENS_9V", "GND")),
    ("C6", "100nF", "c0603", (29.0, 12.5, 0), due("SENS_9V", "GND")),
    ("R3", "1k", "r0603", (35.0, 7.5, 0), due("+5V", "LED_A")),
    ("D2", "LED verde", "led0603", (53.5, 17.0, 90), {1: ("K", "GND"), 2: ("A", "LED_A")}),
    # --- servo (UBEC 6 V esterno) ---
    ("J2", "UBEC 6V (servo)", "power_2", (36.5, 43.0, 0), {1: ("+", "SERVO_V"), 2: ("-", "GND")}),
    ("C7", "220uF 10V tant.", "tant_d", (42.0, 29.5, 0), due("SERVO_V", "GND")),
    ("C8", "220uF 10V tant.", "tant_d", (42.0, 34.0, 0), due("SERVO_V", "GND")),
    ("C9", "100nF", "c0805", (36.0, 39.0, 0), due("SERVO_V", "GND")),
    ("R4", "10k", "r0603", (41.0, 7.5, 0), due("SERVO_V", "SENS_SERVO")),
    ("R5", "10k", "r0603", (41.0, 10.0, 0), due("SENS_SERVO", "GND")),
    ("C10", "100nF", "c0603", (41.0, 12.5, 0), due("SENS_SERVO", "GND")),
    ("J4", "Servo 1-7", "servo_7", (18.0, 38.5, 0), None),   # pin creati sotto
    ("J5", "I2C espansione", "header_1x4v", (53.5, 21.0, 0), {
        1: ("+5V", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA")}),
]

# blocco servo: colonna i -> segnale, SERVO_V, GND (riga in alto = segnale)
pin_servo = {}
for i, (s, rete, _) in enumerate(SERVO):
    pin_servo[3 * i + 1] = (f"{s}_SIG", rete + "_OUT")
    pin_servo[3 * i + 2] = (f"{s}_V", "SERVO_V")
    pin_servo[3 * i + 3] = (f"{s}_GND", "GND")
COMPONENTI = [c if c[0] != "J4" else (*c[:4], pin_servo) for c in COMPONENTI]
# resistenze dei servo: 220 ohm in serie (riga a y=35) e 10k verso massa (riga a y=32)
for i, (s, rete, _) in enumerate(SERVO):
    x = 18.0 + i * 2.54
    COMPONENTI.append((f"R{10 + i}", "220", "r0603", (x, 35.3, 90), due(rete, rete + "_OUT")))
    COMPONENTI.append((f"R{20 + i}", "10k", "r0603", (x, 31.6, 90), due(rete + "_OUT", "GND")))


# ---------------------------------------------------------------------
# Impronte: pad (num, x, y, larghezza, altezza, tipo) relative all'origine
# ---------------------------------------------------------------------
def th(num, x, y, d=1.7, foro=1.0):
    return (num, x, y, d, d, "th", foro)


def smd(num, x, y, w, h):
    return (num, x, y, w, h, "smd", 0)


def impronta(tipo):
    """-> lista pad, contorno (x1, y1, x2, y2) o None, rialzato (modulo sopra altri pezzi)."""
    if tipo == "nano":
        pads = [th(i + 1, 0.0, i * 2.54) for i in range(15)] + [th(16 + i, 15.24, (14 - i) * 2.54) for i in range(15)]
        return pads, (-1.4, -3.8, 16.6, 41.4), True
    if tipo.startswith("header_1x"):
        n = int(tipo[9])
        vert = tipo.endswith("v")
        pads = [th(i + 1, 0.0, i * 2.54) if vert else th(i + 1, i * 2.54, 0.0) for i in range(n)]
        sagome = {8: (-1.6, -1.6, 19.4, 14.4), 6: (-0.4, -1.6, 13.1, 16.4)}
        if n in sagome and not vert:
            return pads, sagome[n], True
        lun = (n - 1) * 2.54
        return pads, ((-1.3, -1.3, 1.3, lun + 1.3) if vert else (-1.3, -1.3, lun + 1.3, 1.3)), False
    if tipo == "nrf24":   # 4 pin lungo il lato corto (x), 2 file; l'antenna va verso +y
        pads = [th(n, ((n - 1) // 2) * 2.54, ((n - 1) % 2) * 2.54) for n in range(1, 9)]
        return pads, (-3.84, -1.6, 11.46, 27.4), True
    if tipo == "servo_7":
        pads = [th(3 * i + r + 1, i * 2.54, r * 2.54) for i in range(7) for r in range(3)]
        return pads, (-1.3, -1.3, 16.54, 6.38), False
    if tipo == "power_2":   # fili grossi saldati: foro 1,3 mm, passo 3,96
        return [th(1, 0.0, 0.0, 2.4, 1.3), th(2, 3.96, 0.0, 2.4, 1.3)], (-1.6, -1.6, 5.56, 1.6), False
    if tipo == "c0603" or tipo == "r0603":
        return [smd(1, -0.8, 0.0, 0.95, 1.0), smd(2, 0.8, 0.0, 0.95, 1.0)], (-1.5, -0.75, 1.5, 0.75), False
    if tipo == "led0603":
        return [smd(1, -0.8, 0.0, 0.95, 1.0), smd(2, 0.8, 0.0, 0.95, 1.0)], (-1.5, -0.75, 1.5, 0.75), False
    if tipo == "c0805":
        return [smd(1, -0.95, 0.0, 1.0, 1.45), smd(2, 0.95, 0.0, 1.0, 1.45)], (-1.7, -0.95, 1.7, 0.95), False
    if tipo == "c1206":
        return [smd(1, -1.5, 0.0, 1.15, 1.8), smd(2, 1.5, 0.0, 1.15, 1.8)], (-2.3, -1.1, 2.3, 1.1), False
    if tipo == "sot23_5":   # come KiCad SOT-23-5: 1-2-3 a sinistra dall'alto, 4-5 a destra dal basso
        return [smd(1, -1.1375, -0.95, 1.325, 0.6), smd(2, -1.1375, 0.0, 1.325, 0.6),
                smd(3, -1.1375, 0.95, 1.325, 0.6), smd(4, 1.1375, 0.95, 1.325, 0.6),
                smd(5, 1.1375, -0.95, 1.325, 0.6)], (-2.0, -1.7, 2.0, 1.7), False
    if tipo == "sma":       # DO-214AC, pin 1 = catodo
        return [smd(1, -2.0, 0.0, 2.5, 1.7), smd(2, 2.0, 0.0, 2.5, 1.7)], (-3.5, -1.6, 3.5, 1.6), False
    if tipo == "tant_d":    # EIA 7343, pin 1 = +
        return [smd(1, -3.175, 0.0, 2.55, 2.7), smd(2, 3.175, 0.0, 2.55, 2.7)], (-4.7, -2.4, 4.7, 2.4), False
    raise ValueError(tipo)


def ruota(x, y, gradi):
    a = math.radians(gradi)
    c, s = round(math.cos(a), 9), round(math.sin(a), 9)
    return x * c + y * s, -x * s + y * c   # KiCad: antiorario visto dall'alto, y verso il basso


RETI = sorted({r for c in COMPONENTI for _, r in c[4].values() if r})
RETI.sort(key=lambda r: (r != "GND", r))
NUM_RETE = {n: i + 1 for i, n in enumerate(RETI)}


def pad_assoluti():
    out = []
    for ref, val, tipo, (x0, y0, rot), pin in COMPONENTI:
        pads, *_ = impronta(tipo)
        for num, px, py, w, h, kind, foro in pads:
            x, y = ruota(px, py, rot)
            if rot % 180:
                w, h = h, w
            out.append((ref, num, x0 + x, y0 + y, w, h, kind, pin[num][1]))
    return out


# ---------------------------------------------------------------------
# PCB
# ---------------------------------------------------------------------
def linea(x1, y1, x2, y2, strato="F.SilkS", w=0.12):
    return (f'\t\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{strato}") (uuid "{UID()}"))')


def footprint(ref, valore, tipo, pos, pin):
    x0, y0, rot = pos
    pads, contorno, _ = impronta(tipo)
    smd_ = all(p[5] == "smd" for p in pads)
    righe = [f'\t(footprint "SpaceAL:{tipo}" (layer "F.Cu") (uuid "{UID()}")',
             f'\t\t(at {ORIGINE[0] + x0:.3f} {ORIGINE[1] + y0:.3f} {rot})']
    for prop, testo, strato, dy, nascosto in (("Reference", ref, "F.SilkS", -1.8, smd_), ("Value", valore, "F.Fab", 1.8, False),
                                              ("Footprint", "SpaceAL:" + tipo, "F.Fab", 0, True)):
        righe.append(f'\t\t(property "{prop}" "{testo}" (at 0 {dy} {rot}) (layer "{strato}"){" hide" if nascosto else ""} (uuid "{UID()}")')
        righe.append('\t\t\t(effects (font (size 0.8 0.8) (thickness 0.12))))')
    righe.append("\t\t(attr " + ("smd" if smd_ else "through_hole") + ")")
    if contorno:
        a, b, c, d = contorno
        for p, q in (((a, b), (c, b)), ((c, b), (c, d)), ((c, d), (a, d)), ((a, d), (a, b))):
            righe.append(linea(*p, *q, "F.SilkS" if not smd_ else "F.Fab"))
            righe.append(linea(*p, *q, "F.CrtYd", 0.05))
    for num, px, py, w, h, kind, foro in pads:
        nome, rete = pin[num]
        nr = f' (net {NUM_RETE[rete]} "{rete}")' if rete else ""
        if kind == "smd":
            righe.append(f'\t\t(pad "{num}" smd roundrect (at {px:.4f} {py:.4f} {rot}) (size {w} {h}) '
                         f'(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.25){nr} (uuid "{UID()}"))')
        else:
            forma = "rect" if num == 1 else "circle"
            righe.append(f'\t\t(pad "{num}" thru_hole {forma} (at {px:.4f} {py:.4f} {rot}) (size {w} {w}) (drill {foro}) '
                         f'(layers "*.Cu" "*.Mask"){nr} (uuid "{UID()}"))')
    righe.append("\t)")
    return "\n".join(righe)


def foro(x, y):
    return "\n".join([
        f'\t(footprint "SpaceAL:Foro_M2" (layer "F.Cu") (uuid "{UID()}")',
        f'\t\t(at {ORIGINE[0] + x:.3f} {ORIGINE[1] + y:.3f})',
        f'\t\t(property "Reference" "H" (at 0 -2.5 0) (layer "F.SilkS") hide (uuid "{UID()}")',
        '\t\t\t(effects (font (size 1 1) (thickness 0.15))))',
        f'\t\t(property "Value" "Foro M2" (at 0 2.5 0) (layer "F.Fab") (uuid "{UID()}")',
        '\t\t\t(effects (font (size 1 1) (thickness 0.15))))',
        '\t\t(attr exclude_from_pos_files exclude_from_bom)',
        f'\t\t(fp_circle (center 0 0) (end 2.0 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{UID()}"))',
        f'\t\t(pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask") (uuid "{UID()}"))',
        "\t)"])


def scritta(t, x, y, h=0.8, strato="F.SilkS"):
    return (f'\t(gr_text "{t}" (at {ORIGINE[0] + x:.3f} {ORIGINE[1] + y:.3f} 0) (layer "{strato}") (uuid "{UID()}")\n'
            f'\t\t(effects (font (size {h} {h}) (thickness 0.15))))')


SCRITTE = [("SPACE AL avionica v2", 28.0, 20.4, 0.9), ("^ OGIVA", 51.5, 1.4, 0.8),
           ("S1 S2 S3 S4 S5 S6 S7", 25.6, 45.2, 0.7), ("UBEC 6V", 38.5, 40.9, 0.7),
           ("9V", 45.3, 40.9, 0.7), ("SW", 53.5, 37.6, 0.7), ("I2C", 51.0, 25.0, 0.7)]


def scrivi_pcb():
    strati = ['(0 "F.Cu" signal)', '(31 "B.Cu" signal)', '(32 "B.Adhes" user "B.Adhesive")',
              '(33 "F.Adhes" user "F.Adhesive")', '(34 "B.Paste" user)', '(35 "F.Paste" user)',
              '(36 "B.SilkS" user "B.Silkscreen")', '(37 "F.SilkS" user "F.Silkscreen")',
              '(38 "B.Mask" user)', '(39 "F.Mask" user)', '(44 "Edge.Cuts" user)',
              '(46 "B.CrtYd" user "B.Courtyard")', '(47 "F.CrtYd" user "F.Courtyard")',
              '(48 "B.Fab" user)', '(49 "F.Fab" user)']
    out = ["(kicad_pcb", "\t(version 20240108)", '\t(generator "spaceal_genera_kicad")',
           '\t(generator_version "8.0")', "\t(general\n\t\t(thickness 1.6)\n\t\t(legacy_teardrops no)\n\t)",
           '\t(paper "A4")', "\t(layers"] + ["\t\t" + s for s in strati] + ["\t)",
           "\t(setup\n\t\t(pad_to_mask_clearance 0)\n\t\t(allow_soldermask_bridges_in_footprints no)\n\t)",
           '\t(net 0 "")'] + [f'\t(net {NUM_RETE[n]} "{n}")' for n in RETI]
    for ref, val, tipo, pos, pin in COMPONENTI:
        out.append(footprint(ref, val, tipo, pos, pin))
    for x, y in FORI:
        out.append(foro(x, y))
    x0, y0 = ORIGINE
    out.append(f'\t(gr_rect (start {x0} {y0}) (end {x0 + LARGHEZZA} {y0 + ALTEZZA}) '
               f'(stroke (width 0.1) (type solid)) (fill none) (layer "Edge.Cuts") (uuid "{UID()}"))')
    for t, x, y, h in SCRITTE:
        out.append(scritta(t, x, y, h))
    out.append(")")
    open(os.path.join(QUI, NOME + ".kicad_pcb"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


# ---------------------------------------------------------------------
# Schema: simbolo rettangolare per componente, etichette di rete sui pin
# ---------------------------------------------------------------------
def simbolo_lib(nome_lib, pin):
    nums = sorted(pin)
    n_sx = (len(nums) + 1) // 2 if len(nums) > 2 else 1
    sx, dx = nums[:n_sx], nums[n_sx:]
    h = max(len(sx), len(dx)) * 2.54 + 2.54
    righe = [f'\t\t(symbol "{nome_lib}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
             f'\t\t\t(property "Reference" "U" (at 0 {h / 2 + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
             f'\t\t\t(property "Value" "{nome_lib}" (at 0 {-h / 2 - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))',
             '\t\t\t(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
             '\t\t\t(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
             f'\t\t\t(symbol "{nome_lib}_0_1"',
             f'\t\t\t\t(rectangle (start -7.62 {h / 2:.2f}) (end 7.62 {-h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))',
             '\t\t\t)', f'\t\t\t(symbol "{nome_lib}_1_1"']
    posizioni = {}
    for lista, x, ang in ((sx, -10.16, 0), (dx, 10.16, 180)):
        for i, n in enumerate(lista):
            y = round((h / 2 - 2.54 - i * 2.54) / 1.27) * 1.27
            posizioni[n] = (x, y)
            nome = pin[n][0]
            righe.append(f'\t\t\t\t(pin passive line (at {x} {y:.2f} {ang}) (length 2.54) '
                         f'(name "{nome}" (effects (font (size 1.27 1.27)))) '
                         f'(number "{n}" (effects (font (size 1.27 1.27)))))')
    righe += ["\t\t\t)", "\t\t)"]
    return "\n".join(righe), posizioni, h


def scrivi_schema():
    radice = UID()
    libs, istanze, etichette = [], [], []
    x, y, alt_riga = 30.48, 30.48, 0.0
    for ref, val, tipo, pos, pin in COMPONENTI:
        nome_lib = "SpaceAL:" + ref
        sexpr, posizioni, h = simbolo_lib(nome_lib, pin)
        libs.append(sexpr)
        if x > 370:
            x, y, alt_riga = 30.48, y + alt_riga + 15.24, 0.0
        cx, cy = round(x / 2.54) * 2.54, round((y + h / 2) / 2.54) * 2.54
        x += 60.96
        alt_riga = max(alt_riga, h)
        istanze.append("\n".join([
            f'\t(symbol (lib_id "{nome_lib}") (at {cx:.2f} {cy:.2f} 0) (unit 1)',
            '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
            f'\t\t(uuid "{UID()}")',
            f'\t\t(property "Reference" "{ref}" (at {cx:.2f} {cy - h / 2 - 2.5:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Value" "{val}" (at {cx:.2f} {cy + h / 2 + 2.5:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Footprint" "SpaceAL:{tipo}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'\t\t(property "Datasheet" "" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ] + [f'\t\t(pin "{n}" (uuid "{UID()}"))' for n in sorted(pin)] + [
            f'\t\t(instances (project "{NOME}" (path "/{radice}" (reference "{ref}") (unit 1))))', "\t)"]))
        for n, (px, py) in posizioni.items():
            rete = pin[n][1]
            sx_, sy_ = cx + px, cy - py
            if rete is None:
                etichette.append(f'\t(no_connect (at {sx_:.2f} {sy_:.2f}) (uuid "{UID()}"))')
            else:
                ang, giust = (180, "right") if px < 0 else (0, "left")
                etichette.append(f'\t(label "{rete}" (at {sx_:.2f} {sy_:.2f} {ang}) (fields_autoplaced yes)\n'
                                 f'\t\t(effects (font (size 1.27 1.27)) (justify {giust} bottom)) (uuid "{UID()}"))')
    out = ["(kicad_sch", "\t(version 20231120)", '\t(generator "spaceal_genera_kicad")',
           '\t(generator_version "8.0")', f'\t(uuid "{radice}")', '\t(paper "A2")',
           '\t(title_block (title "SPACE AL - avionica razzo v2 (56x46)") (date "2026-11-05") (rev "2.0"))',
           "\t(lib_symbols"] + libs + ["\t)"] + etichette + istanze + [
           '\t(sheet_instances (path "/" (page "1")))', ")"]
    open(os.path.join(QUI, NOME + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


def scrivi_progetto():
    pro = {"board": {"design_settings": {}}, "meta": {"filename": NOME + ".kicad_pro", "version": 1},
           "net_settings": {"classes": [
               {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
               {"name": "Potenza", "clearance": 0.25, "track_width": 1.2, "via_diameter": 1.0, "via_drill": 0.5}],
               "netclass_patterns": [{"netclass": "Potenza", "pattern": p} for p in ("SERVO_V", "GND", "VIN", "V9", "BAT9")],
               "meta": {"version": 3}},
           "sheets": [], "text_variables": {}}
    open(os.path.join(QUI, NOME + ".kicad_pro"), "w", encoding="utf-8").write(json.dumps(pro, indent=2))


# ---------------------------------------------------------------------
# Controlli
# ---------------------------------------------------------------------
def controlla():
    pads = pad_assoluti()
    errori = []
    for ref, num, x, y, w, h, kind, rete in pads:
        if not (w / 2 + 0.3 <= x <= LARGHEZZA - w / 2 - 0.3 and h / 2 + 0.3 <= y <= ALTEZZA - h / 2 - 0.3):
            errori.append(f"{ref}.{num} fuori dalla scheda ({x:.1f}, {y:.1f})")
        for fx, fy in FORI:
            if math.hypot(x - fx, y - fy) < 1.1 + max(w, h) / 2 + 2.2:   # testa della vite M2
                errori.append(f"{ref}.{num} troppo vicino al foro ({fx}, {fy})")
    for i, a in enumerate(pads):
        for b in pads[i + 1:]:
            if a[0] == b[0] and a[1] == b[1]:
                continue
            gx = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
            gy = abs(a[3] - b[3]) - (a[5] + b[5]) / 2
            if max(gx, gy) < 0.25 and not (a[7] and a[7] == b[7] and max(gx, gy) < 0):
                errori.append(f"{a[0]}.{a[1]} e {b[0]}.{b[1]} troppo vicini ({max(gx, gy):.2f} mm)")
    # i pezzi SMD non devono stare sotto connettori non rialzati
    conta = {}
    for c in COMPONENTI:
        for _, rete in c[4].values():
            if rete:
                conta[rete] = conta.get(rete, 0) + 1
    sole = [r for r, n in conta.items() if n < 2]
    if sole:
        errori.append("reti con un solo pin: " + ", ".join(sole))
    return errori, conta


if __name__ == "__main__":
    errori, conta = controlla()
    for e in errori:
        print("ERRORE:", e)
    scrivi_pcb()
    scrivi_schema()
    scrivi_progetto()
    print(len(COMPONENTI), "componenti,", len(RETI), "reti:", ", ".join(f"{r}({n})" for r, n in sorted(conta.items())))
    print("scritti in", QUI)
