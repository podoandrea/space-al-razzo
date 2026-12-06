# Scheda avionica del razzo — v3 con STM32 (novembre 2026)

**56 × 46 mm**, stessi fori M2 della v2. Chip saldati sulla scheda al posto dei
moduli: STM32F103C8T6, MS5611, ADXL375, slot microSD; restano su connettore solo
la radio nRF24L01 e i servo. Generata da `genera_kicad.py` in formato KiCad 8; si
apre in **EasyEDA Pro** con l'importazione KiCad. `anteprima_pcb.svg` mostra la
disposizione (tratteggiato il modulo radio, che sta rialzato).

Versioni precedenti: `v2-compatta-56x46/` (Arduino Nano Every + moduli) e
`v1-moduli-70x85/`.

> **Stato (16 novembre 2026):** importata in EasyEDA Pro come progetto
> `spaceal_avionica_kicad`. Lì U3, U4 e J8 sono già sostituiti con i componenti
> LCSC (MS561101BA03-50 C15639, ADXL375BCCZ C579466, TF-01A C91145), l'Auto Route
> è al 100 %, c'è il piano di massa GND sul lato inferiore e il DRC non dà errori
> di distanze. I file
> KiCad di questa cartella hanno ancora le impronte disegnate a mano: se
> reimporti lo zip, quei tre passaggi vanno rifatti.
>
> In EasyEDA: via 0,6/0,3 mm (l'importazione li scambia), piste da 1 mm su
> SERVO_V, VBAT e VSW. L'avviso DRC "Netlist Error" va ignorato: non premere
> "Apply Changes", cancellerebbe i due fori di fissaggio.

## Aprirla in EasyEDA Pro

1. **File → Importa → KiCad**, scegli `spaceal_avionica_kicad.zip`.
2. **Sostituisci tre impronte con quelle della libreria LCSC** (clic sul
   componente → Impronta → cerca il codice). Le mie sono disegnate dalle misure
   dei datasheet e servono solo per il piazzamento:

   | Rif. | Componente | Codice LCSC da cercare |
   |---|---|---|
   | U3 | MS5611-01BA03 | cerca "MS5611-01BA03" |
   | U4 | ADXL375BCCZ | cerca "ADXL375" |
   | J8 | slot microSD a molla TF-01A | C91145 |

   Dopo la sostituzione controlla che i numeri dei pin corrispondano a quelli
   dello schema (per la microSD: 2 = CS, 3 = MOSI, 4 = VDD, 5 = SCK, 6 = GND,
   7 = MISO).
3. Regole di progetto: piste da 1,2 mm per SERVO_V, GND, VBAT, VSW, VIN; 0,25 mm
   per il resto. Poi **Percorso → Auto Route**.
4. Piano di massa (Copper Area) su GND sul lato inferiore, poi **DRC**.
5. **Fabbricazione → Gerber**, più BOM e Pick&Place: MS5611 e ADXL375 hanno i
   contatti sotto il chip e non si saldano col saldatore, vanno fatti montare
   (JLCPCB) o saldati con piastra e pasta.

## Alimentazione — una sola batteria

**Due delle tue LiPo 1S 3,7 V 800 mAh in serie** (2S, 7,4 V) su J1.

Una sola cella non basta: i servo vogliono 4,8–6 V e una cella dà 3,0–4,2 V.
Alzare la tensione con un convertitore chiederebbe alla cella 5–6 A durante gli
sforzi dei servo da 15 kg, troppo per il suo connettore piccolo. Due in serie
fanno un unico pacco che alimenta tutto.

```
2S 7,4 V → J1 → interruttore (J3) → VSW ─┬→ J2 → UBEC esterno 5–6 V → J7 → 7 servo
                                         └→ diodo SS34 → AMS1117 → 3,3 V elettronica
```

- Mettile in serie solo se sono cariche uguali, e ricaricale separate col loro
  caricatore.
- L'interruttore porta anche la corrente dei servo: prendine uno da almeno 5 A.
- Un UBEC da 6 V smette di regolare quando il pacco scende verso 7 V: se i servo
  perdono forza a batteria mezza scarica, impostalo a 5 V.
- La scheda misura la batteria su PB0 (partitore 20k/10k) e il rail dei servo su
  PB1 (10k/10k).
- Autonomia indicativa: l'elettronica consuma circa 60–100 mA; il resto degli
  800 mAh va ai servo.

## Pin dell'STM32F103C8T6

| Funzione | Pin |
|---|---|
| Servo S1 ogiva / S2 TVC X / S3 TVC Y / S4 | PA0 / PA1 / PA2 / PA3 |
| Servo S5 / S6 / S7 | PB8 / PB9 / PA8 |
| I2C1 (MS5611 0x77, ADXL375 0x53, J5) | PB6 SCL, PB7 SDA |
| nRF24L01 (SPI1) | PA5 SCK, PA6 MISO, PA7 MOSI, PA4 CSN, PB10 CE, PB11 IRQ |
| microSD (SPI2) | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS |
| Buzzer | PB5 (alto = suona) |
| Ponticello di armamento JP1 | PC14 (inserito = basso = disarmato) |
| ADXL375 INT1 | PC15 |
| LED di stato | PC13 (basso = acceso) |
| Misura batteria / rail servo | PB0 / PB1 |
| Seriale / SWD (J6) | PA9 TX, PA10 RX / PA13 SWDIO, PA14 SWCLK |

Servo: riga in alto del blocco = segnale, centro = +V, sotto = GND. Su ogni
segnale 220 Ω in serie e 10 kΩ verso massa (servo fermi all'accensione).

J6 (da sinistra): 3V3, SWDIO, SWCLK, GND, TX, RX. La scheda non ha la USB: si
programma con un **ST-Link V2** (pochi euro) dall'Arduino IDE con il core
"STM32 MCU based boards", scheda *Generic STM32F103C8*.

## Manca il giroscopio

La lista di questa versione non ha l'MPU6050, e l'ADXL375 misura solo
accelerazioni (±200 g): senza giroscopio la stabilizzazione con i servo TVC non
ha pitch e roll. **J5** (3V3, GND, SCL, SDA, in alto a destra) è lì per
collegare il GY-521 della v2 o un altro giroscopio I2C.

## Componenti

| Rif. | Valore | Contenitore | Note |
|---|---|---|---|
| U1 | STM32F103C8T6 | LQFP-48 | chip saldato: costa come una Blue Pill ma la scheda resta piatta e si monta insieme agli altri SMD |
| Y1, C11, C12 | 8 MHz, 2 × 20 pF | 3225, 0603 | quarzo |
| C13–C18 | 4 × 100 nF, 1 µF, 4,7 µF | 0603 | attorno all'STM32 |
| C19, R6 | 100 nF, 10 k | 0603 | reset, BOOT0 a massa |
| U3 | MS5611-01BA03 | LGA-8 3 × 5 | barometro; va tenuto al buio e con l'aria libera di arrivarci |
| U4 | ADXL375 | LGA-14 3 × 5 | accelerometro ±200 g |
| C20–C22, R30, R31 | 100 nF, 100 nF, 1 µF, 2 × 4,7 k | 0603 | sensori, pull-up I2C |
| M3 | nRF24L01 | 2 × 4 femmina | modulo, antenna verso il basso; C4 10 µF + C5 100 nF |
| J8, C23, C24 | microSD, 100 nF, 10 µF | TF-01A, 0603, 0805 | la scheda entra dal bordo destro |
| BZ1 | buzzer attivo 3 V | 12 mm, passo 7,6 | Q1 S8050 (SOT-23), R32 1 k, R33 10 k, D3 1N4148W (SOD-123) |
| JP1, R34 | ponticello, 10 k | 1 × 2 | armamento |
| U2 | AMS1117-3.3 | SOT-223 | 3,3 V; C1 10 µF 25 V (1206), C2 22 µF (1206) |
| D1 | SS34 | SMA | protegge l'elettronica dall'inversione e dai cali dei servo |
| D2 + R3, D4 + R8 | LED + 1 k | 0603 | verde = acceso, blu = stato |
| R1, R2, C6 | 20 k, 10 k, 100 nF | 0603 | misura batteria |
| R4, R5, C10 | 10 k, 10 k, 100 nF | 0603 | misura rail servo |
| C7, C8, C9 | 2 × 220 µF 10 V, 100 nF | tantalio D, 0805 | rail servo |
| R10–R16, R20–R26 | 220 Ω, 10 k | 0603 | segnali servo |
| J1, J2, J3, J7 | batteria, UBEC in, interruttore, UBEC out | 2 piazzole (foro 1,3) | fili saldati |
| J4 | 7 servo | 3 × 7 maschio | |
| J5, J6 | I2C, SWD + seriale | 1 × 4, 1 × 6 | |

## Cosa resta da fare

- Sostituire le tre impronte, sbrogliare e fare il DRC in EasyEDA.
- Portare il firmware su STM32: `arduino/razzo/razzo.ino` è scritto per il Nano
  Every con MPU6050 e va adattato ai nuovi pin, all'ADXL375 e alla microSD.
