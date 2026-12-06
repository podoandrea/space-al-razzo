# Protocollo dei dati di telemetria

Questo documento descrive il formato a basso livello dei dati scambiati
tra il razzo/payload e la stazione di terra, per entrambe le catene di
acquisizione supportate dal progetto.

## 1. Modalità radio (nRF24L01)

La trasmissione avviene tramite moduli **nRF24L01**, con i seguenti
parametri radio (configurabili in `src/config.py`):

| Parametro | Valore predefinito |
|---|---|
| Canale | 76 |
| Data rate | 1 Mbps |
| Potenza | massima (PA_MAX) |
| Dimensione payload | 32 byte |
| Indirizzo pipe di lettura | `00001` |

### Sequenza dei pacchetti

Per ogni ciclo di lettura vengono inviati **4 pacchetti consecutivi**,
ciascuno da 32 byte, di cui solo i primi 4 byte sono significativi
(intero a 32 bit, little-endian, formato `struct` `<i`):

| Ordine | Contenuto | Significato |
|---|---|---|
| 1 | `pitch` (int32) | Inclinazione sull'asse di beccheggio |
| 2 | `roll` (int32) | Inclinazione sull'asse di rollio |
| 3 | `alt` (int32) | Altitudine in metri (o unità coerente col sensore) |
| 4 | `paracadute` (int32) | `0` = chiuso, `1` = aperto |

Il lato ricevente (`radio_reader.py`) legge i quattro pacchetti in
sequenza stretta: se un pacchetto non arriva entro il timeout previsto,
la lettura viene interrotta e ritentata al ciclo successivo, per
evitare di disallineare la sequenza pitch → roll → alt → paracadute.

**Nota per il firmware trasmittente:** è importante inviare i 4 pacchetti
nello stesso ordine ad ogni ciclo, poiché il ricevitore non include un
identificatore di campo nel payload.

## 2. Modalità seriale (Arduino/USB)

I dati vengono inviati come testo ASCII, una riga per ciclo di lettura,
terminata da newline (`\n`), nel formato:

```
Alt = <float>; X = <float>; Y = <float>; Pr<0|1>
```

Esempio:

```
Alt = 152.30; X = 3.10; Y = -1.85; Pr0
```

### Campi

| Campo | Tipo | Significato |
|---|---|---|
| `Alt` | float | Altitudine in metri. Valori negativi vengono troncati a 0 dal parser. |
| `X` | float | Roll (asse X) |
| `Y` | float | Pitch (asse Y) |
| `Pr` | `0` o `1` | Stato paracadute: `Pr1` = aperto, `Pr0` o assente = chiuso |

### Tolleranza del parser

`serial_reader.py` accetta righe con un sottoinsieme dei campi: i campi
assenti mantengono il valore precedente di default (0 per le coordinate,
`False` per il paracadute) per quella singola lettura. Righe vuote o non
conformi vengono ignorate senza interrompere l'applicazione.

## 3. Stato del paracadute: comportamento "sticky"

In entrambe le modalità, una volta rilevata l'apertura del paracadute
(`paracadute == 1` oppure `Pr1`), lo stato resta "aperto" (icona verde)
per tutta la durata del lancio corrente, anche se i pacchetti successivi
non riportano più il flag a 1. Lo stato torna "chiuso" (icona rossa)
solo dopo un **Reset**, in preparazione del lancio successivo.
