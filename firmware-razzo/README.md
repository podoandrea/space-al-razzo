# Firmware del razzo

Firmware di volo di Space AL per Arduino. Ogni cartella `vX.Y/` contiene lo sketch
esattamente come era in quella versione. Lo sketch sta in `vX.Y/razzo/razzo.ino`
perche' l'Arduino IDE vuole che la cartella abbia lo stesso nome del file.

La versione da caricare oggi sul razzo e' **[v1.6](v1.6/razzo/razzo.ino)**.

La storia completa, con novita' e problemi di ogni versione, e' in
[`CHANGELOG.md`](CHANGELOG.md).

## Versioni

| Versione | Cosa cambia | Data |
|---|---|---|
| [origini-2024](origini-2024/) | primi esperimenti: libreria `Rocket` e uno sketch che la usa | 03/03/2024 |
| [v0.0](v0.0/razzo/razzo.ino) | primo altimetro (BMP085) con apertura del paracadute | |
| [v0.1](v0.1/razzo/razzo.ino) | media delle letture con una funzione dedicata | |
| [v0.2](v0.2/razzo/razzo.ino) | stabilizzatori con MPU6050 e 4 servomotori | |
| [v0.3](v0.3/razzo/razzo.ino) | rilevamento della caduta libera con interrupt dell'MPU6050 | |
| [v0.4](v0.4/razzo/razzo.ino) | stabilizzatori e caduta libera insieme (5 servo) | |
| [v0.5](v0.5/razzo/razzo.ino) | altimetro con registrazione su scheda SD | |
| [v0.6](v0.6/razzo/razzo.ino) | tentativo di unire altimetro, SD e stabilizzatori | |
| [v0.7](v0.7/razzo/razzo.ino) | prima versione completa: caduta libera, stabilizzatori, SD, altimetro | |
| [v1.0](v1.0/razzo/razzo.ino) | riscrittura: telemetria radio nRF24L01 e calcolo di pitch e roll | |
| [v1.1](v1.1/razzo/razzo.ino) | struttura `SensorData` e flag `trustVector` | |
| [v1.2](v1.2/razzo/razzo.ino) | struct packed, compatibilita' tra Arduino e Python | 18/04/2026 |
| [v1.3](v1.3/razzo/razzo.ino) | altimetro BMP180: quota reale nella telemetria | 21/04/2026 |
| v1.4 | accelerometro a 16 g e stato dei sensori nel pacchetto | 11/10/2026 (file non conservato) |
| v1.5 | altimetro MS5611 e paracadute all'apogeo | 11/10/2026 (file non conservato) |
| [v1.6](v1.6/razzo/razzo.ino) | ogiva aperta e chiusa dalla valigetta, apogeo calcolato dall'accelerometro | 24/10/2026 (attuale) |

Della v1.4 e della v1.5 non e' rimasta una copia del file: i loro cambiamenti sono
descritti nel changelog e sono tutti contenuti nella v1.6.

Le date mancanti non sono note: quelle versioni sono state salvate tutte insieme il
21/06/2026. Le date di v1.4, v1.5 e v1.6 vengono dal diario della valigetta
(`computer-di-terra/valigetta-os/PERCORSO.md`).

## Altri sketch

| Cartella | Cosa fa |
|---|---|
| [`prova_ogiva/`](prova_ogiva/prova_ogiva.ino) | prova sul banco del servo che sgancia l'ogiva |
| [`origini-2024/rocket_lib/`](origini-2024/rocket_lib/) | libreria Arduino `Rocket` del 2024, con un esempio |
| [`origini-2024/codice_con_libreria/`](origini-2024/codice_con_libreria/codice_con_libreria.ino) | sketch del 2024 che usa la libreria |

## Caricare il firmware

1. Apri `v1.6/razzo/razzo.ino` con l'Arduino IDE.
2. Scheda: *Arduino megaAVR Boards -> Arduino Nano Every*.
3. Installa la libreria **RF24** (TMRh20) da *Strumenti -> Gestisci librerie*.
   `Wire`, `SPI` e `Servo` sono gia' incluse nell'IDE. Dalla v1.5 l'altimetro MS5611
   si legge senza librerie.
4. Carica lo sketch. Collegamenti e componenti sono in [`../hardware/`](../hardware/).

Le versioni vecchie usano altre librerie (per esempio `Adafruit_BMP085` fino alla
v1.3): sono indicate nel changelog sotto ogni versione.
