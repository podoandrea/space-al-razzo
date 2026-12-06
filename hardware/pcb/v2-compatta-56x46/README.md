# Scheda avionica del razzo — v2 compatta (novembre 2026)

**56 × 46 mm** (la v1 era 70 × 85 mm, ora in `v1-moduli-70x85/`). Generata da
`genera_kicad.py` in formato KiCad 8; si apre in **EasyEDA Pro** con
l'importazione KiCad. `anteprima_pcb.svg` mostra la disposizione: tratteggiati
i moduli, che stanno rialzati sui connettori femmina e sotto cui ci sono i
componenti SMD.

## Aprirla in EasyEDA Pro (programma sul PC)

1. **File → Importa → KiCad**, scegli `spaceal_avionica_kicad.zip` (oppure
   `spaceal_avionica.kicad_pro`). Si importano schema e PCB.
2. Nel PCB: **Percorso → Auto Route**. Prima, nelle regole di progetto, piste da
   1,2 mm per SERVO_V, GND, VIN, V9, BAT9 (passano gli ampere dei servo) e 0,25 mm
   per il resto.
3. Piano di massa (Copper Area) su GND sul lato inferiore, poi **DRC**.
4. **Fabbricazione → Gerber** (e BOM + Pick&Place se fai montare gli SMD a JLCPCB).

## Alimentazione — due batterie, massa in comune

| Ramo | Da dove | A cosa | Perché |
|---|---|---|---|
| Elettronica | pila **9 V** → J1 → interruttore J3 → diodo **SS34** → VIN del Nano | Nano Every (5 V), AP2112K → 3,3 V per la radio, GY-521 e GY-63 dal 5 V | ~100 mA: la 9 V regge per ore; il diodo protegge se la colleghi al contrario |
| Servo | **due LiPo 1S 400 mAh in serie** (2S, 7,4 V) → **UBEC 6 V 5 A** esterno → J2 | i 7 servo sul rail SERVO_V | i servo da 15 kg vanno da 4,8 a 6 V e sotto sforzo assorbono ampere; staccati dall'elettronica, gli spunti non resettano l'Arduino |

- Una LiPo 1S da sola (3,7 V) è sotto i 4,8 V minimi dei servo: servono due in serie.
- Le batterie da 400 mAh e i loro connettori piccoli reggono pochi ampere: i servo
  da 15 kg vanno mossi senza tenerli bloccati sotto sforzo.
- La scheda misura la pila 9 V su A0 (partitore 20k/10k) e il rail dei servo su A2
  (10k/10k), ognuno con un 100 nF di filtro.

## Servo (7)

| Connettore | Pin Nano | Servo |
|---|---|---|
| S1 | D5 | ogiva (9G) |
| S2 | D8 | TVC X — **15 kg** |
| S3 | D7 | TVC Y — **15 kg** |
| S4 | D3 | 9G |
| S5 | D4 | 9G |
| S6 | D6 | 9G |
| S7 | A1 | 9G |

Riga in alto del blocco = segnale, centro = +6 V, sotto = GND (filo marrone in
basso). Su ogni segnale: **220 Ω in serie** (protegge il pin) e **10 kΩ verso
massa** (il servo resta fermo all'accensione, prima che l'Arduino parta).
Sul rail: **2 × 220 µF tantalio** + 100 nF.

## Componenti

| Rif. | Valore | Contenitore | Note |
|---|---|---|---|
| A1 | Arduino Nano Every | 2 × 15 pin femmina | USB verso il bordo destro |
| M1 | GY-521 (MPU6050) | 1 × 8 femmina | INT → D2 |
| M2 | GY-63 (MS5611) | 1 × 6 femmina | **controlla l'ordine dei pin del tuo modulo** |
| M3 | nRF24L01 | 2 × 4 femmina | antenna verso il basso, sporge di qualche mm |
| U1 | AP2112K-3.3 | SOT-23-5 | 3,3 V / 600 mA per la radio |
| D1 | SS34 | SMA | protezione inversione della 9 V |
| D2 + R3 | LED verde + 1 kΩ | 0603 | acceso = 5 V presente |
| C1 | 10 µF 25 V | 1206 | VIN |
| C2, C3 | 1 µF | 0603 | ingresso / uscita AP2112K |
| C4, C5 | 10 µF, 100 nF | 0805, 0603 | vicino alla radio (evita i disturbi) |
| C6, C10 | 100 nF | 0603 | filtri delle misure |
| C7, C8 | 220 µF 10 V | tantalio D (7343) | rail servo |
| C9 | 100 nF | 0805 | rail servo |
| R1, R2 | 20k, 10k | 0603 | misura 9 V |
| R4, R5 | 10k, 10k | 0603 | misura rail servo |
| R10–R16 | 220 Ω | 0603 | in serie ai segnali dei servo |
| R20–R26 | 10 kΩ | 0603 | segnali servo verso massa |
| J1 | pila 9 V | 2 pin | clip della pila |
| J2 | UBEC 6 V | 2 piazzole grandi (foro 1,3) | fili saldati |
| J3 | interruttore | 2 pin | interruttore esterno della 9 V |
| J4 | 7 servo | 3 × 7 maschio | |
| J5 | I2C espansione | 1 × 4 | per un accelerometro ad alta scala (es. ADXL375) |
| H1, H2 | fori M2 | | a 50 mm, come i fori della piastra del modulo C; distanziali da 10 mm |

## Cosa resta da fare

- Il firmware v1.6 usa solo S1 (D5), S2 (D8) e S3 (D7): S4–S7 e le misure su A0/A2
  vanno aggiunte al codice.
- Sensori su chip saldati (invece dei moduli) farebbero la scheda ancora più
  piccola, ma servono le impronte esatte di MPU6050 e MS5611 dalla libreria di
  EasyEDA/LCSC: da fare dentro EasyEDA, non con questo generatore.
