# Scheda avionica v3 — costo dei componenti (novembre 2026)

Prezzi per **una scheda**, in dollari, a quantità 1. "Visto" = letto su
LCSC/EasyEDA o trovato in rete il 16 novembre 2026; "stima" = ordine di
grandezza a memoria, da ricontrollare al momento dell'ordine.

| Componente | Rif. | Codice LCSC | Prezzo | Fonte |
|---|---|---|---|---|
| ADXL375BCCZ (accelerometro ±200 g) | U4 | C579466 | 22,20 | visto |
| MS561101BA03-50 (barometro) | U3 | C15639 | 6,19 | visto |
| STM32F103C8T6 | U1 | C8734 | 1,10 – 1,65 | visto |
| Modulo nRF24L01+ (2 × 4 pin) | M3 | — | 1 – 2 (3 – 5 con PA+LNA) | stima |
| 2 × tantalio 220 µF 10 V | C7, C8 | — | ~1,00 | stima |
| Buzzer attivo 3 V 12 mm | BZ1 | — | ~0,30 | stima |
| Slot microSD TF-01A | J8 | C91145 | 0,19 | visto |
| Quarzo 8 MHz 3225 | Y1 | — | ~0,20 | stima |
| AMS1117-3.3 | U2 | — | ~0,15 | stima |
| SS34, 1N4148W, S8050, 2 LED | D1–D4, Q1 | — | ~0,20 | stima |
| ~50 resistenze e condensatori 0603/0805/1206 | R, C | — | ~0,50 | stima |
| Connettori a pettine (servo, radio, J5, J6, JP1) | J, M3 | — | ~0,50 | stima |
| **Totale componenti** | | | **circa 34 – 38** | |

L'ADXL375 da solo è quasi due terzi del costo.

## Scheda e montaggio (JLCPCB)

| Voce | Prezzo | Fonte |
|---|---|---|
| 5 PCB a 2 strati (la scheda è 56 × 46 mm) | ~2 + spedizione | visto |
| Montaggio SMD: avvio + telaio | ~8 + 1,50 | visto (i valori cambiano tra le fonti) |
| Supplemento per ogni tipo di componente "extended" | ~3 l'uno | visto |

MS5611, ADXL375 e STM32 sono quasi certamente "extended", quindi vanno messi in
conto almeno 9 $ di supplementi. Lo slot TF-01A a JLCPCB risultava a 0 pezzi:
o si salda a mano, o si sceglie uno slot disponibile.

## Fuori dalla scheda

| Voce | Prezzo | Fonte |
|---|---|---|
| UBEC 5–6 V 5 A | 3 – 5 | stima |
| ST-Link V2 (per programmare) | ~3 | stima |
| Batterie 1S 800 mAh | già tue | |

## Stima complessiva

Una scheda montata, con spedizione, sta ragionevolmente tra **60 e 80 $**; le
schede successive dello stesso ordine costano circa 35 $ di componenti l'una.
Il preventivo vero lo dà JLCPCB caricando Gerber, BOM e Pick&Place.
