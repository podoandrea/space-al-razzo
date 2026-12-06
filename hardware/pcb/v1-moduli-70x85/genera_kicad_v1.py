"""
genera_kicad.py - scheda avionica del razzo SPACE AL (v4, novembre 2026)
-----------------------------------------------------------------------
Genera un progetto KiCad 8 (schema + PCB con componenti piazzati e
collegamenti) da importare in EasyEDA Pro: File > Importa > KiCad.
In EasyEDA poi si lancia l'autorouter (Route > Auto Route) e si ordina.

    python genera_kicad.py

Collegamenti uguali al firmware arduino/razzo/razzo.ino (v1.6):
    D5 servo ogiva, D8 ServoX, D7 ServoY, D9 CE e D10 CSN della radio,
    D11/D12/D13 SPI, A4/A5 I2C (MPU6050 + MS5611), A0 tensione batteria.

Moduli su connettori (si saldano i pin, il modulo si toglie):
    Arduino Nano Every, GY-521 (MPU6050), GY-63 (MS5611), nRF24L01.
Alimentazione: LiPo 2S -> interruttore -> VIN del Nano; 3,3 V per la
radio da un AMS1117; 5 V dei servo da un BEC esterno oppure, con il
ponticello JP1, dal 5 V del Nano.

Scheda 70 x 85 mm, verticale sulla piastra del modulo C: in alto il lato
dell'ogiva, in basso quello dell'ugello. Fori M2 a +-25 mm dal centro.
"""

import json
import os
import uuid

QUI = os.path.dirname(os.path.abspath(__file__))
NOME = "spaceal_avionica"
UID = lambda: str(uuid.uuid4())

# ---------------------------------------------------------------------
# Componenti: riferimento, valore, tipo di impronta, pin {numero: (nome, rete)}
# ---------------------------------------------------------------------
NANO = {  # piedinatura dell'Arduino Nano / Nano Every (pin 1 = D1/TX)
    1: ("D1/TX", None), 2: ("D0/RX", None), 3: ("RESET", None), 4: ("GND", "GND"),
    5: ("D2", "MPU_INT"), 6: ("D3", None), 7: ("D4", None), 8: ("D5", "SERVO_OGIVA"),
    9: ("D6", None), 10: ("D7", "SERVO_Y"), 11: ("D8", "SERVO_X"), 12: ("D9", "NRF_CE"),
    13: ("D10", "NRF_CSN"), 14: ("D11", "SPI_MOSI"), 15: ("D12", "SPI_MISO"),
    16: ("D13", "SPI_SCK"), 17: ("3V3", None), 18: ("AREF", None), 19: ("A0", "VBAT_SENSE"),
    20: ("A1", None), 21: ("A2", None), 22: ("A3", None), 23: ("A4/SDA", "SDA"),
    24: ("A5/SCL", "SCL"), 25: ("A6", None), 26: ("A7", None), 27: ("+5V", "+5V"),
    28: ("RESET", None), 29: ("GND", "GND"), 30: ("VIN", "VBAT"),
}

COMPONENTI = [
    # ref, valore, impronta, (x, y, rotazione) sulla scheda, pin
    ("A1", "Arduino Nano Every", "nano", (27.38, 30.0, 0), NANO),
    ("U1", "GY-521 MPU6050", "header_1x8", (48.2, 5.0, 0), {
        1: ("VCC", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA"),
        5: ("XDA", None), 6: ("XCL", None), 7: ("AD0", None), 8: ("INT", "MPU_INT")}),
    ("U2", "GY-63 MS5611", "header_1x6", (49.5, 34.0, 0), {
        1: ("VCC", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA"),
        5: ("CSB", None), 6: ("SDO", None)}),
    ("U3", "nRF24L01", "nrf24", (7.73, 52.0, 0), {
        1: ("GND", "GND"), 2: ("VCC", "+3V3"), 3: ("CE", "NRF_CE"), 4: ("CSN", "NRF_CSN"),
        5: ("SCK", "SPI_SCK"), 6: ("MOSI", "SPI_MOSI"), 7: ("MISO", "SPI_MISO"), 8: ("IRQ", None)}),
    ("U4", "AMS1117-3.3", "sot223", (10.0, 10.0, 0), {
        1: ("GND", "GND"), 2: ("VOUT", "+3V3"), 3: ("VIN", "+5V"), 4: ("VOUT", "+3V3")}),
    ("C1", "470uF 10V", "cap_radial_8", (62.0, 60.0, 0), {1: ("+", "+5V_SERVO"), 2: ("-", "GND")}),
    ("C2", "10uF 10V", "cap_radial_5", (3.0, 18.0, 0), {1: ("+", "+3V3"), 2: ("-", "GND")}),
    ("C3", "100nF", "cap_disc", (13.0, 18.0, 0), {1: ("1", "+3V3"), 2: ("2", "GND")}),
    ("R1", "10k", "res_axial", (20.0, 62.0, 90), {1: ("1", "VBAT"), 2: ("2", "VBAT_SENSE")}),
    ("R2", "10k", "res_axial", (23.0, 62.0, 90), {1: ("1", "VBAT_SENSE"), 2: ("2", "GND")}),
    ("J1", "Servo ogiva (D5)", "header_1x3", (30.0, 4.0, 0), {
        1: ("SIG", "SERVO_OGIVA"), 2: ("+5V", "+5V_SERVO"), 3: ("GND", "GND")}),
    ("J2", "Servo X (D8)", "header_1x3", (48.0, 80.0, 0), {
        1: ("SIG", "SERVO_X"), 2: ("+5V", "+5V_SERVO"), 3: ("GND", "GND")}),
    ("J3", "Servo Y (D7)", "header_1x3", (57.0, 80.0, 0), {
        1: ("SIG", "SERVO_Y"), 2: ("+5V", "+5V_SERVO"), 3: ("GND", "GND")}),
    ("J4", "LiPo 2S", "terminal_2", (5.0, 80.0, 0), {1: ("+", "BAT+"), 2: ("-", "GND")}),
    ("J5", "Interruttore", "header_1x2", (15.0, 80.0, 0), {1: ("A", "BAT+"), 2: ("B", "VBAT")}),
    ("J6", "BEC 5V", "header_1x4", (21.0, 80.0, 0), {
        1: ("VIN", "VBAT"), 2: ("GND", "GND"), 3: ("5V", "+5V_SERVO"), 4: ("GND", "GND")}),
    ("J7", "I2C espansione", "header_1x4", (49.5, 54.0, 0), {
        1: ("+5V", "+5V"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA")}),
    ("JP1", "5V Nano -> servo", "header_1x2", (60.0, 70.0, 0), {1: ("1", "+5V"), 2: ("2", "+5V_SERVO")}),
]
FORI = [(10.0, 26.0), (60.0, 26.0)]
LARGHEZZA, ALTEZZA = 70.0, 85.0
ORIGINE = (100.0, 50.0)  # dove sta la scheda sul foglio del PCB

RETI = ["GND", "+5V", "+3V3", "+5V_SERVO", "VBAT", "BAT+", "VBAT_SENSE", "SDA", "SCL",
        "MPU_INT", "SERVO_OGIVA", "SERVO_X", "SERVO_Y", "NRF_CE", "NRF_CSN",
        "SPI_MOSI", "SPI_MISO", "SPI_SCK"]
NUM_RETE = {n: i + 1 for i, n in enumerate(RETI)}


# ---------------------------------------------------------------------
# Impronte: lista di (numero pad, x, y, forma) relativa al pin 1, contorno
# ---------------------------------------------------------------------
def fila(n, passo=2.54):
    return [(i + 1, i * passo, 0.0) for i in range(n)]


def impronta(tipo):
    """-> (pad [(num, x, y)], tipo pad, contorno serigrafia (x1,y1,x2,y2), testo extra)."""
    if tipo == "nano":
        pads = [(i + 1, 0.0, i * 2.54) for i in range(15)]
        pads += [(16 + i, 15.24, (14 - i) * 2.54) for i in range(15)]
        return pads, "tht", (-1.4, -3.8, 16.6, 41.4), "USB"
    if tipo.startswith("header_1x"):
        n = int(tipo[-1])
        sagome = {8: (-1.6, -2.0, 19.4, 14.0), 6: (-0.4, -2.0, 13.1, 16.0),
                  3: (-1.3, -1.3, 6.4, 1.3), 4: (-1.3, -1.3, 8.9, 1.3), 2: (-1.3, -1.3, 3.8, 1.3)}
        return fila(n), "tht", sagome[n], ""
    if tipo == "nrf24":
        pads = [(n, ((n - 1) % 2) * 2.54, ((n - 1) // 2) * 2.54) for n in range(1, 9)]
        return pads, "tht", (-6.4, -21.4, 8.9, 9.6), "ANTENNA ^"
    if tipo == "sot223":
        return [(1, -2.3, 3.15), (2, 0.0, 3.15), (3, 2.3, 3.15), (4, 0.0, -3.15)], "smd", (-3.4, -1.8, 3.4, 1.8), ""
    if tipo == "cap_radial_8":
        return [(1, 0.0, 0.0), (2, 3.5, 0.0)], "tht", None, "cerchio:1.75:4.2"
    if tipo == "cap_radial_5":
        return [(1, 0.0, 0.0), (2, 2.0, 0.0)], "tht", None, "cerchio:1.0:2.7"
    if tipo == "cap_disc":
        return [(1, 0.0, 0.0), (2, 5.08, 0.0)], "tht", (-1.0, -1.5, 6.1, 1.5), ""
    if tipo == "res_axial":
        return [(1, 0.0, 0.0), (2, 10.16, 0.0)], "tht", (1.5, -1.2, 8.7, 1.2), ""
    if tipo == "terminal_2":
        return [(1, 0.0, 0.0), (2, 5.08, 0.0)], "tht", (-2.6, -4.0, 7.7, 4.0), ""
    raise ValueError(tipo)


def ruota(x, y, gradi):
    if gradi == 0:
        return x, y
    if gradi == 90:   # KiCad: rotazione antioraria vista dall'alto, y in giu'
        return y, -x
    raise ValueError(gradi)


# ---------------------------------------------------------------------
# PCB
# ---------------------------------------------------------------------
def pad_sexpr(num, x, y, tipo, rete, quadrato):
    nr = f'(net {NUM_RETE[rete]} "{rete}")' if rete else ""
    if tipo == "smd":
        w, h = (3.5, 2.0) if num == 4 else (1.5, 2.0)
        return (f'\t\t(pad "{num}" smd rect (at {x:.3f} {y:.3f}) (size {w} {h}) '
                f'(layers "F.Cu" "F.Paste" "F.Mask") {nr} (uuid "{UID()}"))')
    forma = "rect" if quadrato else "circle"
    return (f'\t\t(pad "{num}" thru_hole {forma} (at {x:.3f} {y:.3f}) (size 1.7 1.7) (drill 1.0) '
            f'(layers "*.Cu" "*.Mask") {nr} (uuid "{UID()}"))')


def linea(x1, y1, x2, y2, strato="F.SilkS", w=0.12):
    return (f'\t\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{strato}") (uuid "{UID()}"))')


def testo(t, x, y, strato="F.SilkS", h=1.0, tipo="user"):
    if tipo == "user":
        return (f'\t\t(fp_text user "{t}" (at {x:.3f} {y:.3f}) (layer "{strato}") (uuid "{UID()}")\n'
                f'\t\t\t(effects (font (size {h} {h}) (thickness 0.15))))')
    return ""


def footprint(ref, valore, tipo, pos, pin):
    x0, y0, rot = pos
    pads, forma, contorno, extra = impronta(tipo)
    righe = [f'\t(footprint "SpaceAL:{tipo}" (layer "F.Cu") (uuid "{UID()}")',
             f'\t\t(at {ORIGINE[0] + x0:.3f} {ORIGINE[1] + y0:.3f} {rot})',
             f'\t\t(property "Reference" "{ref}" (at 0 -2.6 {rot}) (layer "F.SilkS") (uuid "{UID()}")',
             '\t\t\t(effects (font (size 1 1) (thickness 0.15))))',
             f'\t\t(property "Value" "{valore}" (at 0 2.6 {rot}) (layer "F.Fab") (uuid "{UID()}")',
             '\t\t\t(effects (font (size 1 1) (thickness 0.15))))',
             f'\t\t(property "Footprint" "SpaceAL:{tipo}" (at 0 0 0) (layer "F.Fab") hide (uuid "{UID()}")',
             '\t\t\t(effects (font (size 1 1) (thickness 0.15))))',
             '\t\t(attr ' + ("smd" if forma == "smd" else "through_hole") + ')']
    if contorno:
        a, b, c, d = contorno
        for p, q in (((a, b), (c, b)), ((c, b), (c, d)), ((c, d), (a, d)), ((a, d), (a, b))):
            righe.append(linea(*ruota(*p, rot), *ruota(*q, rot)))
            righe.append(linea(*ruota(*p, rot), *ruota(*q, rot), "F.CrtYd", 0.05))
    if extra.startswith("cerchio:"):
        _, cx, r = extra.split(":")
        righe.append(f'\t\t(fp_circle (center {float(cx):.3f} 0) (end {float(cx) + float(r):.3f} 0) '
                     f'(stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{UID()}"))')
        righe.append(testo("+", -1.6, -1.6))
    elif extra:
        cx = (contorno[0] + contorno[2]) / 2
        y = contorno[1] + 1.2 if extra.startswith("ANTENNA") else contorno[3] - 1.2
        righe.append(testo(extra, *ruota(cx, y, rot)))
    for num, px, py in pads:
        nome, rete = pin[num]
        x, y = ruota(px, py, rot)
        righe.append(pad_sexpr(num, x, y, forma, rete, num == 1))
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
        f'\t\t(fp_circle (center 0 0) (end 2.5 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "{UID()}"))',
        f'\t\t(pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers "*.Cu" "*.Mask") (uuid "{UID()}"))',
        "\t)"])


def scritta(t, x, y, h=1.2):
    return (f'\t(gr_text "{t}" (at {ORIGINE[0] + x:.3f} {ORIGINE[1] + y:.3f} 0) (layer "F.SilkS") (uuid "{UID()}")\n'
            f'\t\t(effects (font (size {h} {h}) (thickness 0.18))))')


def scrivi_pcb():
    strati = ['(0 "F.Cu" signal)', '(31 "B.Cu" signal)', '(36 "B.SilkS" user "B.Silkscreen")',
              '(37 "F.SilkS" user "F.Silkscreen")', '(38 "B.Mask" user)', '(39 "F.Mask" user)',
              '(34 "B.Paste" user)', '(35 "F.Paste" user)', '(44 "Edge.Cuts" user)',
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
    for t, x, y, h in (("SPACE AL - avionica v4 (2026)", 35.0, 22.5, 1.2), ("OGIVA ^", 35.0, 1.5, 1.0),
                       ("SERVO X  D8", 50.5, 83.2, 0.8), ("SERVO Y  D7", 59.5, 83.2, 0.8),
                       ("LIPO 2S", 7.5, 75.0, 0.8), ("SW", 16.3, 77.6, 0.8), ("BEC 5V", 24.8, 77.6, 0.8),
                       ("I2C", 53.3, 51.8, 0.8), ("JP1: 5V NANO->SERVO", 56.0, 73.0, 0.7),
                       ("SERVO OGIVA D5", 32.5, 7.0, 0.8)):
        out.append(scritta(t, x, y, h))
    out.append(")")
    open(os.path.join(QUI, NOME + ".kicad_pcb"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


# ---------------------------------------------------------------------
# Schema: un simbolo rettangolare per componente, pin a sinistra/destra,
# ogni pin collegato con un'etichetta col nome della rete
# ---------------------------------------------------------------------
def simbolo_lib(nome_lib, pin, n_sx):
    """Pin 1..n_sx a sinistra, gli altri a destra. Coordinate in mm, y in su."""
    nums = sorted(pin)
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
    for lato, lista, x, ang in (("sx", sx, -10.16, 0), ("dx", dx, 10.16, 180)):
        for i, n in enumerate(lista):
            y = h / 2 - 2.54 - i * 2.54
            y = round(y / 1.27) * 1.27
            posizioni[n] = (x, y)
            nome = pin[n][0].replace('"', "")
            tipo = "power_in" if pin[n][1] in ("GND", "+5V", "+3V3", "VBAT", "+5V_SERVO") else "passive"
            righe.append(f'\t\t\t\t(pin {tipo} line (at {x} {y:.2f} {ang}) (length 2.54) '
                         f'(name "{nome}" (effects (font (size 1.27 1.27)))) '
                         f'(number "{n}" (effects (font (size 1.27 1.27)))))')
    righe += ["\t\t\t)", "\t\t)"]
    return "\n".join(righe), posizioni


def scrivi_schema():
    radice = UID()
    libs, istanze, etichette = [], [], []
    colonne = [(40, 40), (110, 40), (180, 40), (40, 130), (110, 130), (180, 130)]
    x, y, col_y = 30.48, 30.48, {}
    for k, (ref, val, tipo, pos, pin) in enumerate(COMPONENTI):
        nome_lib = "SpaceAL:" + ref + "_" + "".join(c for c in val if c.isalnum())
        n_sx = (len(pin) + 1) // 2 if len(pin) > 3 else len(pin)
        sexpr, posizioni = simbolo_lib(nome_lib, pin, n_sx)
        libs.append(sexpr)
        cx = 38.1 + (k % 4) * 63.5
        cy = 38.1 + (k // 4) * 50.8
        if ref == "A1":
            cy += 0
        cx, cy = round(cx / 1.27) * 1.27, round(cy / 1.27) * 1.27
        istanze.append("\n".join([
            f'\t(symbol (lib_id "{nome_lib}") (at {cx:.2f} {cy:.2f} 0) (unit 1)',
            '\t\t(exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)',
            f'\t\t(uuid "{UID()}")',
            f'\t\t(property "Reference" "{ref}" (at {cx:.2f} {cy - 3 - len(pin) * 1.4:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Value" "{val}" (at {cx:.2f} {cy + 3 + len(pin) * 1.4:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Footprint" "SpaceAL:{tipo}" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
            f'\t\t(property "Datasheet" "" (at {cx:.2f} {cy:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        ] + [f'\t\t(pin "{n}" (uuid "{UID()}"))' for n in sorted(pin)] + [
            f'\t\t(instances (project "{NOME}" (path "/{radice}" (reference "{ref}") (unit 1))))',
            "\t)"]))
        for n, (px, py) in posizioni.items():
            rete = pin[n][1]
            sx_ = cx + px
            sy_ = cy - py
            if rete is None:
                etichette.append(f'\t(no_connect (at {sx_:.2f} {sy_:.2f}) (uuid "{UID()}"))')
            else:
                ang = 180 if px < 0 else 0
                giust = "right" if px < 0 else "left"
                etichette.append(f'\t(label "{rete}" (at {sx_:.2f} {sy_:.2f} {ang}) (fields_autoplaced yes)\n'
                                 f'\t\t(effects (font (size 1.27 1.27)) (justify {giust} bottom)) (uuid "{UID()}"))')
    out = ["(kicad_sch", "\t(version 20231120)", '\t(generator "spaceal_genera_kicad")',
           '\t(generator_version "8.0")', f'\t(uuid "{radice}")', '\t(paper "A3")',
           '\t(title_block (title "SPACE AL - avionica razzo v4") (date "2026-11-05") (rev "4.0"))',
           "\t(lib_symbols"] + libs + ["\t)"] + etichette + istanze + [
           '\t(sheet_instances (path "/" (page "1")))', ")"]
    open(os.path.join(QUI, NOME + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


def scrivi_progetto():
    pro = {"board": {"design_settings": {}}, "meta": {"filename": NOME + ".kicad_pro", "version": 1},
           "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.3,
                                          "via_diameter": 0.8, "via_drill": 0.4}],
                            "meta": {"version": 3}},
           "sheets": [], "text_variables": {}}
    open(os.path.join(QUI, NOME + ".kicad_pro"), "w", encoding="utf-8").write(json.dumps(pro, indent=2))


def controlla():
    """Ogni rete deve avere almeno due pin; nessun pin fuori dalla scheda."""
    conta = {r: 0 for r in RETI}
    for ref, val, tipo, pos, pin in COMPONENTI:
        for n, (nome, rete) in pin.items():
            if rete:
                conta[rete] += 1
        pads, *_ = impronta(tipo)
        for num, px, py in pads:
            x, y = ruota(px, py, pos[2])
            x, y = pos[0] + x, pos[1] + y
            assert 1 <= x <= LARGHEZZA - 1 and 1 <= y <= ALTEZZA - 1, (ref, num, x, y)
    sole = [r for r, c in conta.items() if c < 2]
    assert not sole, sole
    return conta


if __name__ == "__main__":
    conta = controlla()
    scrivi_pcb()
    scrivi_schema()
    scrivi_progetto()
    print("reti:", ", ".join(f"{r} ({c})" for r, c in conta.items()))
    print("scritti", NOME + ".kicad_pro/.kicad_sch/.kicad_pcb in", QUI)
