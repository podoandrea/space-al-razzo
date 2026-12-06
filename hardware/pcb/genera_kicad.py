"""
genera_kicad.py - scheda avionica del razzo SPACE AL, v3 (novembre 2026)
------------------------------------------------------------------------
Scheda 56 x 46 mm (stessi fori M2 della v2) con i chip saldati:
STM32F103C8T6 (LQFP-48), MS5611 (barometro), ADXL375 (accelerometro +-200 g),
slot microSD, nRF24L01 (modulo 2x4), 7 servo, buzzer, ponticello di armamento.
La v2 con Arduino Nano e moduli e' in v2-compatta-56x46/.

    python genera_kicad.py

Genera spaceal_avionica.kicad_pro/.kicad_sch/.kicad_pcb (KiCad 8) e lo zip
da importare in EasyEDA Pro (File > Importa > KiCad); poi Auto Route.

ALIMENTAZIONE (una sola batteria)
  Due LiPo 1S 3,7 V 800 mAh in serie (2S, 7,4 V) -> J1 -> interruttore J3 -> VSW
    - VSW -> J2 -> UBEC esterno 5-6 V -> J7 -> rail SERVO_V (7 servo)
    - VSW -> diodo SS34 -> AMS1117-3.3 -> +3V3 (STM32, sensori, radio, SD)

PIN DELL'STM32
  Servo   S1 PA0 ogiva | S2 PA1 TVC X | S3 PA2 TVC Y | S4 PA3 | S5 PB8 | S6 PB9 | S7 PA8
  I2C1    PB6 SCL, PB7 SDA   -> MS5611 (0x77), ADXL375 (0x53)
  SPI1    PA5 SCK, PA6 MISO, PA7 MOSI -> nRF24L01 (CSN PA4, CE PB10, IRQ PB11)
  SPI2    PB13 SCK, PB14 MISO, PB15 MOSI -> microSD (CS PB12)
  PB0     misura batteria (20k/10k)    PB1  misura rail servo (10k/10k)
  PB5     buzzer (transistor)          PC13 LED di stato (acceso a livello basso)
  PC14    ponticello di armamento (inserito = basso = disarmato)
  PC15    ADXL375 INT1
  PA9/PA10 seriale, PA13/PA14 SWD (connettore J6, per ST-Link)
  J5      I2C di espansione (3V3, GND, SCL, SDA) per un giroscopio
"""

import json
import math
import os
import uuid
import zipfile

QUI = os.path.dirname(os.path.abspath(__file__))
NOME = "spaceal_avionica"
UID = lambda: str(uuid.uuid4())
LARGHEZZA, ALTEZZA = 56.0, 46.0
ORIGINE = (100.0, 50.0)
FORI = [(3.0, 43.0), (53.0, 43.0)]   # M2, 50 mm come i fori della piastra del modulo C

STM32 = {
    1: ("VBAT", "+3V3"), 2: ("PC13", "LED_ST"), 3: ("PC14", "ARM"), 4: ("PC15", "ADXL_INT"),
    5: ("OSC_IN", "OSC_IN"), 6: ("OSC_OUT", "OSC_OUT"), 7: ("NRST", "NRST"), 8: ("VSSA", "GND"),
    9: ("VDDA", "+3V3"), 10: ("PA0", "PWM_S1"), 11: ("PA1", "PWM_S2"), 12: ("PA2", "PWM_S3"),
    13: ("PA3", "PWM_S4"), 14: ("PA4", "NRF_CSN"), 15: ("PA5", "NRF_SCK"), 16: ("PA6", "NRF_MISO"),
    17: ("PA7", "NRF_MOSI"), 18: ("PB0", "SENS_BAT"), 19: ("PB1", "SENS_SERVO"), 20: ("PB2/BOOT1", "GND"),
    21: ("PB10", "NRF_CE"), 22: ("PB11", "NRF_IRQ"), 23: ("VSS", "GND"), 24: ("VDD", "+3V3"),
    25: ("PB12", "SD_CS"), 26: ("PB13", "SD_SCK"), 27: ("PB14", "SD_MISO"), 28: ("PB15", "SD_MOSI"),
    29: ("PA8", "PWM_S7"), 30: ("PA9/TX", "TX"), 31: ("PA10/RX", "RX"), 32: ("PA11", None),
    33: ("PA12", None), 34: ("PA13/SWDIO", "SWDIO"), 35: ("VSS", "GND"), 36: ("VDD", "+3V3"),
    37: ("PA14/SWCLK", "SWCLK"), 38: ("PA15", None), 39: ("PB3", None), 40: ("PB4", None),
    41: ("PB5", "BUZ"), 42: ("PB6/SCL", "SCL"), 43: ("PB7/SDA", "SDA"), 44: ("BOOT0", "BOOT0"),
    45: ("PB8", "PWM_S5"), 46: ("PB9", "PWM_S6"), 47: ("VSS", "GND"), 48: ("VDD", "+3V3"),
}

SERVO = [  # (servo, segnale dell'STM32, descrizione)
    ("S1", "PWM_S1", "ogiva PA0"), ("S2", "PWM_S2", "TVC X PA1 15kg"), ("S3", "PWM_S3", "TVC Y PA2 15kg"),
    ("S4", "PWM_S4", "PA3"), ("S5", "PWM_S5", "PB8"), ("S6", "PWM_S6", "PB9"), ("S7", "PWM_S7", "PA8")]


def due(a, b):
    return {1: ("1", a), 2: ("2", b)}


# ref, valore, impronta, (x, y, rotazione), pin
COMPONENTI = [
    # --- microcontrollore ---
    ("U1", "STM32F103C8T6", "lqfp48", (29.0, 11.0, 0), STM32),
    ("Y1", "8MHz 3225", "xtal3225", (17.0, 11.0, 0), {
        1: ("X1", "OSC_IN"), 2: ("GND", "GND"), 3: ("X2", "OSC_OUT"), 4: ("GND", "GND")}),
    ("C11", "20pF", "c0603", (17.0, 7.8, 0), due("OSC_IN", "GND")),
    ("C12", "20pF", "c0603", (17.0, 14.2, 0), due("OSC_OUT", "GND")),
    ("C13", "100nF", "c0603", (26.5, 4.6, 0), due("+3V3", "GND")),
    ("C14", "100nF", "c0603", (30.0, 4.6, 0), due("+3V3", "GND")),
    ("C15", "100nF", "c0603", (33.5, 4.6, 0), due("+3V3", "GND")),
    ("C16", "100nF", "c0603", (21.5, 8.0, 90), due("+3V3", "GND")),
    ("C17", "1uF", "c0603", (21.5, 14.0, 90), due("+3V3", "GND")),
    ("C18", "4.7uF", "c0603", (36.5, 8.0, 90), due("+3V3", "GND")),
    ("C19", "100nF", "c0603", (36.5, 11.5, 90), due("NRST", "GND")),
    ("R6", "10k", "r0603", (36.5, 15.0, 90), due("BOOT0", "GND")),
    ("J6", "SWD + seriale", "header_1x6", (13.0, 1.8, 0), {
        1: ("3V3", "+3V3"), 2: ("SWDIO", "SWDIO"), 3: ("SWCLK", "SWCLK"), 4: ("GND", "GND"),
        5: ("TX", "TX"), 6: ("RX", "RX")}),
    ("R8", "1k", "r0603", (54.5, 14.5, 90), due("+3V3", "LED_ST_A")),
    ("D4", "LED blu (stato)", "led0603", (54.5, 11.0, 90), {1: ("K", "LED_ST"), 2: ("A", "LED_ST_A")}),
    # --- sensori (I2C) ---
    ("U3", "MS5611-01BA03", "lga8_ms5611", (6.5, 6.0, 0), {
        1: ("VDD", "+3V3"), 2: ("PS", "+3V3"), 3: ("GND", "GND"), 4: ("CSB", "GND"),
        5: ("CSB", "GND"), 6: ("SDO", None), 7: ("SDA", "SDA"), 8: ("SCL", "SCL")}),
    ("U4", "ADXL375", "lga14_adxl", (6.5, 14.5, 0), {
        1: ("VDDIO", "+3V3"), 2: ("GND", "GND"), 3: ("RES", None), 4: ("GND", "GND"),
        5: ("GND", "GND"), 6: ("VS", "+3V3"), 7: ("CS", "+3V3"), 8: ("INT1", "ADXL_INT"),
        9: ("INT2", None), 10: ("NC", None), 11: ("RES", None), 12: ("SDO/ALT", "GND"),
        13: ("SDA", "SDA"), 14: ("SCL", "SCL")}),
    ("C20", "100nF", "c0603", (11.0, 4.0, 0), due("+3V3", "GND")),
    ("R30", "4.7k", "r0603", (11.0, 6.5, 0), due("+3V3", "SDA")),
    ("R31", "4.7k", "r0603", (11.0, 9.0, 0), due("+3V3", "SCL")),
    ("C21", "100nF", "c0603", (11.0, 12.5, 0), due("+3V3", "GND")),
    ("C22", "1uF", "c0603", (11.0, 15.0, 0), due("+3V3", "GND")),
    ("J5", "I2C espansione (giroscopio)", "header_1x4", (43.5, 1.8, 0), {
        1: ("3V3", "+3V3"), 2: ("GND", "GND"), 3: ("SCL", "SCL"), 4: ("SDA", "SDA")}),
    # --- radio (modulo 2x4 su connettore femmina) ---
    ("M3", "nRF24L01", "nrf24", (4.5, 22.5, 0), {
        1: ("GND", "GND"), 2: ("VCC", "+3V3"), 3: ("CE", "NRF_CE"), 4: ("CSN", "NRF_CSN"),
        5: ("SCK", "NRF_SCK"), 6: ("MOSI", "NRF_MOSI"), 7: ("MISO", "NRF_MISO"), 8: ("IRQ", "NRF_IRQ")}),
    ("C4", "10uF", "c0805", (8.5, 28.5, 0), due("+3V3", "GND")),
    ("C5", "100nF", "c0603", (12.5, 28.5, 0), due("+3V3", "GND")),
    # --- microSD (SPI2) ---
    ("J8", "microSD TF-01A", "microsd", (48.7, 27.3, 90), {
        1: ("DAT2", None), 2: ("CS", "SD_CS"), 3: ("MOSI", "SD_MOSI"), 4: ("VDD", "+3V3"),
        5: ("SCK", "SD_SCK"), 6: ("VSS", "GND"), 7: ("MISO", "SD_MISO"), 8: ("DAT1", None),
        9: ("SHELL", "GND")}),
    ("C23", "100nF", "c0603", (38.0, 20.5, 0), due("+3V3", "GND")),
    ("C24", "10uF", "c0805", (38.0, 23.0, 0), due("+3V3", "GND")),
    # --- buzzer attivo 3 V con transistor ---
    ("BZ1", "Buzzer 3V 12mm", "buzzer12", (29.0, 23.8, 0), {1: ("+", "+3V3"), 2: ("-", "BUZ_C")}),
    ("Q1", "S8050", "sot23", (38.0, 26.5, 0), {1: ("B", "BUZ_B"), 2: ("E", "GND"), 3: ("C", "BUZ_C")}),
    ("R32", "1k", "r0603", (38.0, 29.5, 0), due("BUZ", "BUZ_B")),
    ("R33", "10k", "r0603", (38.0, 31.5, 0), due("BUZ_B", "GND")),
    ("D3", "1N4148W", "sod123", (38.0, 34.3, 0), {1: ("K", "+3V3"), 2: ("A", "BUZ_C")}),
    # --- ponticello di armamento ---
    ("JP1", "Armamento", "header_1x2v", (1.8, 9.0, 0), {1: ("ARM", "ARM"), 2: ("GND", "GND")}),
    ("R34", "10k", "r0603", (2.0, 15.5, 90), due("+3V3", "ARM")),
    # --- alimentazione: una batteria 2S ---
    ("J1", "Batteria 2S", "power_2", (36.5, 43.0, 0), {1: ("+", "VBAT"), 2: ("-", "GND")}),
    ("J3", "Interruttore", "power_2", (44.42, 43.0, 0), {1: ("A", "VBAT"), 2: ("B", "VSW")}),
    ("J2", "UBEC ingresso", "power_2", (36.5, 38.5, 0), {1: ("+", "VSW"), 2: ("-", "GND")}),
    ("J7", "UBEC uscita (servo)", "power_2", (44.42, 38.5, 0), {1: ("-", "GND"), 2: ("+", "SERVO_V")}),
    ("D1", "SS34", "sma", (48.0, 13.5, 0), {1: ("K", "VIN"), 2: ("A", "VSW")}),
    ("C1", "10uF 25V", "c1206", (41.0, 13.5, 0), due("VIN", "GND")),
    ("U2", "AMS1117-3.3", "sot223", (48.0, 7.0, 0), {
        1: ("GND", "GND"), 2: ("VOUT", "+3V3"), 3: ("VIN", "VIN"), 4: ("VOUT", "+3V3")}),
    ("C2", "22uF", "c1206", (40.5, 6.0, 90), due("+3V3", "GND")),
    ("R3", "1k", "r0603", (54.5, 7.5, 90), due("+3V3", "LED_A")),
    ("D2", "LED verde (acceso)", "led0603", (54.5, 4.0, 90), {1: ("K", "GND"), 2: ("A", "LED_A")}),
    ("R1", "20k", "r0603", (39.0, 17.6, 0), due("VSW", "SENS_BAT")),
    ("R2", "10k", "r0603", (42.5, 17.6, 0), due("SENS_BAT", "GND")),
    ("C6", "100nF", "c0603", (46.0, 17.6, 0), due("SENS_BAT", "GND")),
    # --- servo (UBEC esterno) ---
    ("C7", "220uF 10V tant.", "tant_d", (10.0, 33.5, 0), due("SERVO_V", "GND")),
    ("C8", "220uF 10V tant.", "tant_d", (10.0, 38.6, 0), due("SERVO_V", "GND")),
    ("C9", "100nF", "c0805", (10.0, 43.3, 0), due("SERVO_V", "GND")),
    ("R4", "10k", "r0603", (13.5, 18.3, 0), due("SERVO_V", "SENS_SERVO")),
    ("R5", "10k", "r0603", (17.0, 18.3, 0), due("SENS_SERVO", "GND")),
    ("C10", "100nF", "c0603", (20.5, 18.3, 0), due("SENS_SERVO", "GND")),
    ("J4", "Servo 1-7", "servo_7", (18.0, 38.5, 0), None),   # pin creati sotto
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
    if tipo.startswith("header_1x"):
        n = int(tipo[9])
        vert = tipo.endswith("v")
        pads = [th(i + 1, 0.0, i * 2.54) if vert else th(i + 1, i * 2.54, 0.0) for i in range(n)]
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
    if tipo == "buzzer12":  # buzzer tondo 12 mm, passo 7,6; pin 1 = +
        return [th(1, -3.8, 0.0, 1.8, 0.9), th(2, 3.8, 0.0, 1.8, 0.9)], (-6.1, -6.1, 6.1, 6.1), False
    if tipo in ("c0603", "r0603", "led0603"):
        return [smd(1, -0.8, 0.0, 0.95, 1.0), smd(2, 0.8, 0.0, 0.95, 1.0)], (-1.5, -0.75, 1.5, 0.75), False
    if tipo == "c0805":
        return [smd(1, -0.95, 0.0, 1.0, 1.45), smd(2, 0.95, 0.0, 1.0, 1.45)], (-1.7, -0.95, 1.7, 0.95), False
    if tipo == "c1206":
        return [smd(1, -1.5, 0.0, 1.15, 1.8), smd(2, 1.5, 0.0, 1.15, 1.8)], (-2.3, -1.1, 2.3, 1.1), False
    if tipo == "sot23":     # 1-2 a sinistra dall'alto, 3 a destra
        return [smd(1, -0.9375, -0.95, 1.475, 0.6), smd(2, -0.9375, 0.95, 1.475, 0.6),
                smd(3, 0.9375, 0.0, 1.475, 0.6)], (-1.7, -1.6, 1.7, 1.6), False
    if tipo == "sot223":    # 1-2-3 a sinistra dall'alto, 4 = aletta a destra
        return [smd(1, -3.15, -2.3, 2.0, 1.5), smd(2, -3.15, 0.0, 2.0, 1.5), smd(3, -3.15, 2.3, 2.0, 1.5),
                smd(4, 3.15, 0.0, 2.0, 3.8)], (-4.4, -3.5, 4.4, 3.5), False
    if tipo == "sod123":    # pin 1 = catodo
        return [smd(1, -1.65, 0.0, 0.9, 1.2), smd(2, 1.65, 0.0, 0.9, 1.2)], (-2.4, -1.0, 2.4, 1.0), False
    if tipo == "sma":       # DO-214AC, pin 1 = catodo
        return [smd(1, -2.0, 0.0, 2.5, 1.7), smd(2, 2.0, 0.0, 2.5, 1.7)], (-3.5, -1.6, 3.5, 1.6), False
    if tipo == "tant_d":    # EIA 7343, pin 1 = +
        return [smd(1, -3.175, 0.0, 2.55, 2.7), smd(2, 3.175, 0.0, 2.55, 2.7)], (-4.7, -2.4, 4.7, 2.4), False
    if tipo == "xtal3225":  # quarzo 3,2 x 2,5: 1 e 3 = quarzo, 2 e 4 = massa
        return [smd(1, -1.1, 0.85, 1.4, 1.2), smd(2, 1.1, 0.85, 1.4, 1.2),
                smd(3, 1.1, -0.85, 1.4, 1.2), smd(4, -1.1, -0.85, 1.4, 1.2)], (-2.0, -1.65, 2.0, 1.65), False
    if tipo == "lqfp48":    # 7 x 7 mm, passo 0,5; pin 1 in alto a sinistra, senso antiorario
        p, c = [], 4.1625
        for i in range(12):
            d = -2.75 + i * 0.5
            p += [smd(1 + i, -c, d, 1.475, 0.3), smd(13 + i, d, c, 0.3, 1.475),
                  smd(25 + i, c, -d, 1.475, 0.3), smd(37 + i, -d, -c, 0.3, 1.475)]
        return p, (-5.1, -5.1, 5.1, 5.1), False
    if tipo == "lga8_ms5611":   # 3 x 5 mm, passo 1,25: 1-4 a sinistra dall'alto, 5-8 a destra dal basso
        p = [smd(1 + i, -1.2, -1.875 + i * 1.25, 1.1, 0.6) for i in range(4)]
        p += [smd(5 + i, 1.2, 1.875 - i * 1.25, 1.1, 0.6) for i in range(4)]
        return p, (-1.9, -2.7, 1.9, 2.7), False
    if tipo == "lga14_adxl":    # 3 x 5 mm, passo 0,8: 1-6 a sinistra, 7 in basso, 8-13 a destra, 14 in alto
        p = [smd(1 + i, -1.1, -2.0 + i * 0.8, 1.145, 0.55) for i in range(6)]
        p += [smd(7, 0.0, 2.1, 0.55, 1.145)]
        p += [smd(8 + i, 1.1, 2.0 - i * 0.8, 1.145, 0.55) for i in range(6)]
        p += [smd(14, 0.0, -2.1, 0.55, 1.145)]
        return p, (-1.9, -2.9, 1.9, 2.9), False
    if tipo == "microsd":   # segnaposto: contatti a -y, la scheda entra da +y. DA SOSTITUIRE con l'impronta LCSC
        p = [smd(n, 3.85 - (n - 1) * 1.1, -6.9, 0.7, 1.5) for n in range(1, 9)]
        p += [smd(9, sx * 7.0, y, 1.2, 2.0) for sx in (-1, 1) for y in (-5.0, 5.5)]
        return p, (-7.35, -7.6, 7.35, 7.3), False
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


def foro(x, y, n):
    return "\n".join([
        f'\t(footprint "SpaceAL:Foro_M2" (layer "F.Cu") (uuid "{UID()}")',
        f'\t\t(at {ORIGINE[0] + x:.3f} {ORIGINE[1] + y:.3f})',
        f'\t\t(property "Reference" "H{n}" (at 0 -2.5 0) (layer "F.SilkS") hide (uuid "{UID()}")',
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


SCRITTE = [("SPACE AL v3", 35.0, 1.9, 0.8), ("3V3 IO CK G TX RX", 19.4, 4.2, 0.6),
           ("S1 S2 S3 S4 S5 S6 S7", 25.6, 45.6, 0.7), ("BAT 2S", 38.5, 45.6, 0.6), ("SW", 46.4, 45.6, 0.6),
           ("UBEC IN", 38.5, 36.6, 0.6), ("OUT", 46.4, 36.6, 0.6), ("ARM", 2.2, 6.8, 0.6)]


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
    for n, (x, y) in enumerate(FORI, 1):
        out.append(foro(x, y, n))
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
           '\t(title_block (title "SPACE AL - avionica razzo v3 STM32 (56x46)") (date "2026-11-15") (rev "3.0"))',
           "\t(lib_symbols"] + libs + ["\t)"] + etichette + istanze + [
           '\t(sheet_instances (path "/" (page "1")))', ")"]
    open(os.path.join(QUI, NOME + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")


def scrivi_progetto():
    pro = {"board": {"design_settings": {}}, "meta": {"filename": NOME + ".kicad_pro", "version": 1},
           "net_settings": {"classes": [
               {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3},
               {"name": "Potenza", "clearance": 0.25, "track_width": 1.2, "via_diameter": 1.0, "via_drill": 0.5}],
               "netclass_patterns": [{"netclass": "Potenza", "pattern": p} for p in ("SERVO_V", "GND", "VIN", "VSW", "VBAT")],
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
            if a[0] == b[0]:   # stessa impronta: distanze gia' fissate dal contenitore
                continue
            gx = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
            gy = abs(a[3] - b[3]) - (a[5] + b[5]) / 2
            if max(gx, gy) < 0.25 and not (a[7] and a[7] == b[7] and max(gx, gy) < 0):
                errori.append(f"{a[0]}.{a[1]} e {b[0]}.{b[1]} troppo vicini ({max(gx, gy):.2f} mm)")
    # gli ingombri dei pezzi non rialzati non devono sovrapporsi
    box = []
    for ref, val, tipo, (x0, y0, rot), pin in COMPONENTI:
        _, contorno, rialzato = impronta(tipo)
        if contorno and not rialzato:
            a, b, c, d = contorno
            q = [ruota(*v, rot) for v in ((a, b), (c, d))]
            xs, ys = sorted(v[0] for v in q), sorted(v[1] for v in q)
            box.append((ref, x0 + xs[0], y0 + ys[0], x0 + xs[1], y0 + ys[1]))
    for i, a in enumerate(box):
        if a[1] < 0 or a[2] < 0 or a[3] > LARGHEZZA or a[4] > ALTEZZA:
            errori.append(f"{a[0]} esce dalla scheda")
        for b in box[i + 1:]:
            if min(a[3], b[3]) - max(a[1], b[1]) > 0.05 and min(a[4], b[4]) - max(a[2], b[2]) > 0.05:
                errori.append(f"{a[0]} e {b[0]} si sovrappongono")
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
    with zipfile.ZipFile(os.path.join(QUI, NOME + "_kicad.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for est in (".kicad_pro", ".kicad_sch", ".kicad_pcb"):
            z.write(os.path.join(QUI, NOME + est), NOME + est)
    print(len(COMPONENTI), "componenti,", len(RETI), "reti:", ", ".join(f"{r}({n})" for r, n in sorted(conta.items())))
    print("scritti in", QUI)
