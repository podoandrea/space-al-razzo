# Hardware

Componenti e collegamenti del razzo e della stazione di terra, e la scheda avionica
progettata in KiCad.

## Razzo (firmware v1.6)

| Componente | Collegamento |
|---|---|
| Arduino Nano Every | scheda principale |
| MPU6050, scheda GY-521 (accelerometro e giroscopio, a 16 g) | I2C: SDA -> A4, SCL -> A5, indirizzo `0x68` |
| MS5611, scheda GY-63 (altimetro) | I2C sullo stesso bus, indirizzo `0x77` (o `0x76`), VCC -> 5 V |
| nRF24L01 (radio 2,4 GHz) | SPI, CE -> D9, CSN -> D10 |
| Servo X (stabilizzazione) | D8 |
| Servo Y (stabilizzazione) | D7 |
| Servo dello sgancio del paracadute (SG90 / MG90S) | D5, angoli 45 gradi (ogiva bloccata) e 135 gradi (ogiva libera) |

Radio: canale 100, indirizzo `"ABCDE"`, 250 kbps.

## Stazione di terra (valigetta)

| Componente | Collegamento |
|---|---|
| Raspberry Pi 2 Model B (1 GB) | computer della valigetta |
| Display 10,1" HDMI con touch USB | HDMI e USB |
| nRF24L01 | CE -> GPIO25 (pin 22), CSN -> CE0 (GPIO8), SCK/MOSI/MISO -> GPIO11/10/9, VCC -> 3,3 V; consigliato un condensatore da 10 uF tra VCC e GND |
| Pulsanti AVVIA / PAUSA / RESET / STORICO | GPIO 6 / 13 / 19 / 26 (pin 31 / 33 / 35 / 37), l'altro capo al GND comune (pin 39) |

La centrale meteo (BME280, ADS1115, sensore di pressione della bottiglia, anemometro
e banderuola) e' descritta nel README di
[`computer-di-terra/valigetta-raspberry/`](../computer-di-terra/valigetta-raspberry/README.md).

## Scheda avionica (PCB)

La cartella [`pcb/`](pcb/) contiene la scheda in formato KiCad 8 (si apre anche in
EasyEDA Pro) e lo script Python che la genera.

| Versione | Dimensioni | Cosa cambia | Cartella |
|---|---|---|---|
| v1 | 70 x 85 mm | prima scheda, con i moduli su connettori | [`pcb/v1-moduli-70x85/`](pcb/v1-moduli-70x85/) |
| v2 | 56 x 46 mm | scheda compatta con Arduino Nano Every e moduli | [`pcb/v2-compatta-56x46/`](pcb/v2-compatta-56x46/) |
| v3 | 56 x 46 mm | **attuale**: STM32F103, MS5611, ADXL375 e slot microSD saldati sulla scheda; una sola batteria 2S | [`pcb/`](pcb/) |

Per la v3 ci sono anche i file per farla produrre (Gerber, BOM e Pick and Place del
16/11/2026) in [`pcb/fabbricazione/`](pcb/fabbricazione/), e i costi in
[`pcb/COSTI.md`](pcb/COSTI.md). Istruzioni, alimentazione e pin dell'STM32 sono nel
[README della scheda](pcb/README.md).

La v3 non e' ancora usata dal firmware: il firmware v1.6 gira sull'Arduino Nano Every
collegato come nella tabella sopra.
