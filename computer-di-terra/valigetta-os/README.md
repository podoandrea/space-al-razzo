# Valigetta OS — os-v0.3 (sperimentale)

Lo schermo della stazione di terra trasformato in un **"sistema operativo"**:
accendi il Raspberry Pi e parte direttamente la schermata SPACE AL a schermo
intero, senza desktop e senza browser. Le grafiche sono disegnate a mano con
**pygame**, quindi si possono personalizzare in ogni dettaglio.

**La versione pronta da copiare sul Raspberry è in [`valigetta-raspberry/`](../valigetta-raspberry/)**:
contiene solo il codice e un README, ed è indipendente da `computer-di-terra/`.
Questa cartella resta il laboratorio, con il diario [`PERCORSO.md`](PERCORSO.md).

È un esperimento separato dalla dashboard Dash in
[`computer-di-terra/`](../computer-di-terra/), che resta com'è. Il diario dei
passi fatti e da fare è in [`PERCORSO.md`](PERCORSO.md).

**Hardware di riferimento:** Raspberry Pi 2 (1 GB) e display touchscreen 10.1"
HDMI con touch via USB.

## File

| File | Ruolo |
|---|---|
| [`src/schermo.py`](src/schermo.py) | **il programma**: grafica, touch, pulsanti GPIO |
| [`src/radio_v13.py`](src/radio_v13.py) | ricezione radio nRF24L01 nel formato del firmware del razzo **v1.3** |
| [`src/lanci.py`](src/lanci.py) | registro dei lanci: salvataggio su disco ed esportazione CSV |
| [`src/chiavetta.py`](src/chiavetta.py) | copia del CSV sulla chiavetta USB |
| [`src/sorgente_demo.py`](src/sorgente_demo.py) | lancio simulato con pacchetti identici a quelli del razzo, per le prove sul PC |
| [`sistema/installa.sh`](sistema/installa.sh) | installazione sul Raspberry e avvio automatico |
| [`sistema/spaceal-schermo.service`](sistema/spaceal-schermo.service) | servizio systemd che lancia il programma all'accensione |
| [`assets/logo.png`](assets/logo.png) | logo SPACE AL senza sfondo, per la schermata di caricamento |
| [`PERCORSO.md`](PERCORSO.md) | diario: tappe, prove fatte, problemi trovati |

Da `computer-di-terra/src` vengono riusati `config.py` (pin dei pulsanti),
`state.py` e `gpio_compat.py`, senza modificarli.

## Comunicazione con il razzo

Il razzo e la stazione di terra comunicano **solo via radio nRF24L01**.
`radio_v13.py` riceve esattamente quello che trasmette
[`razzo.ino`](../../arduino/razzo/razzo.ino) v1.3:

| | Valore |
|---|---|
| Canale | 100 |
| Indirizzo | `ABCDE` |
| Velocità | 250 kbps |
| Pacchetto | 32 byte: i primi 20 sono 5 interi little-endian `Pitch, Roll, altitudine (cm), paracadute (0/1), Amp (g×10)`, il resto è riempimento a zero |

Sullo schermo l'altitudine è convertita in metri e `Amp` in g.

### Paracadute: doppio controllo

Il firmware manda `paracadute = 1` **in un solo pacchetto**, poi torna a 0 e
resta muto per 1,5 s (`delay(500)` + `delay(1000)`). Per non dipendere da
quell'unico pacchetto, lo schermo:

1. accende l'indicatore quando arriva `paracadute = 1` e lo tiene acceso fino a RESET;
2. rifà a terra **la stessa regola del firmware** (`RilevatoreCaduta`, copia
   delle righe 112–128 di `razzo.ino`) sull'accelerazione `Amp`, che arriva in
   ogni pacchetto. Se il pacchetto del paracadute va perso, l'indicatore si
   accende lo stesso con la scritta **"APERTO (rilevato da terra)"**.

Il firmware non va modificato.

La dashboard Dash (`computer-di-terra/src/radio_reader.py`) usa ancora il
protocollo vecchio: canale 76, 4 pacchetti separati.

## Schermata

- **Altitudine (m)** e **Accelerazione (g)**: due grafici nel tempo. Il lancio in
  corso è azzurro; con STORICO compaiono anche gli ultimi 4 lanci (L1, L2…).
- Nel grafico dell'accelerazione un **pallino verde** segna il momento in cui si
  è aperto il paracadute, per ogni lancio visibile.
- A destra: cronometro, altitudine e accelerazione attuali, assetto, paracadute.
- Pulsanti: **AVVIA**, **PAUSA**, **RESET** (archivia il lancio), **STORICO**, **CSV**.

## Lanci e file CSV

- Mentre il cronometro è avviato vengono registrati tutti i pacchetti del lancio:
  tempo, altitudine, accelerazione, pitch, roll e momento di apertura del paracadute.
- **RESET** archivia il lancio in `lanci/lanci.jsonl`, così resta anche dopo lo
  spegnimento. Premi RESET prima di spegnere, altrimenti il lancio in corso si perde.
- **CSV** scrive un file con **tutti i lanci** (anche quello in corso), per esempio
  `lanci_2026-10-06_15-42.csv`:
  - con una **chiavetta USB** inserita, il file viene copiato lì. Sul Raspberry
    la chiavetta viene smontata subito dopo e si può togliere appena compare il
    messaggio verde. Formati supportati: FAT32 ed exFAT;
  - senza chiavetta, il file resta nella cartella `lanci/` del Raspberry. Puoi
    prenderlo dal PC con `scp utente@raspberrypi.local:raspberry/valigetta-os/lanci/*.csv .`

Esempio di CSV. Separatore `;` e virgola decimale, così si apre direttamente con
Excel in italiano:

```
Lancio;Data e ora;Tempo (s);Altitudine (m);Accelerazione (g);Pitch (gradi);Roll (gradi);Paracadute
1;2026-10-06 15:42;3,30;5,12;3,50;4;-2;CHIUSO
1;2026-10-06 15:42;3,40;6,66;0,20;-4;-3;APERTO
```

Giorno, ora e minuti di inizio di ogni lancio compaiono **solo nel CSV**, non
sullo schermo.

**Attenzione all'orologio:** il Raspberry Pi 2 non ha un orologio a batteria.
Prende l'ora da internet; senza rete, al campo, riparte dall'ultima ora salvata e
la data nel CSV sarebbe sbagliata. Le soluzioni sono collegarlo all'hotspot del
telefono o montare un modulo RTC DS3231 (vedi [`PERCORSO.md`](PERCORSO.md)).

## Prova sul PC

```bash
pip install -r requirements.txt
```

```powershell
$env:SPACEAL_INPUT_MODE = "demo"; python src/schermo.py
```

Si apre una finestra 1024×600 con un lancio simulato che si comporta come il
firmware v1.3: stessi pacchetti, stessa regola per il paracadute, stessa pausa
di 1,5 s dopo l'apertura. I pacchetti passano dallo stesso decodificatore della
radio, quindi sul PC si prova anche la lettura dei dati. Il mouse fa da touch.

Per provare cosa succede se il pacchetto del paracadute va perso:

```powershell
$env:SPACEAL_INPUT_MODE = "demo"; $env:SPACEAL_DEMO_PERDI_PARACADUTE = "1"; python src/schermo.py
```
**ESC** chiude il programma, **F** passa a schermo intero.

## Installazione sul Raspberry Pi

1. Scrivi su una microSD **Raspberry Pi OS Lite (32-bit)** con Raspberry Pi
   Imager. Nelle impostazioni dell'Imager attiva SSH, utente/password e Wi-Fi.
2. Accendi il Pi, collegati in SSH e porta sul Pi l'intera cartella
   `raspberry` del progetto, che deve contenere sia `valigetta-os/` sia
   `computer-di-terra/`. Puoi usare `git clone` se il repository è su GitHub,
   oppure copiarla dal PC:
   ```bash
   scp -r raspberry utente@raspberrypi.local:~
   ```
3. Installa:
   ```bash
   cd raspberry/valigetta-os
   bash sistema/installa.sh
   sudo reboot
   ```

Per i comandi utili, la pulizia della schermata di avvio e i problemi noti vedi
[`PERCORSO.md`](PERCORSO.md).

## Impostazioni

| Variabile | Default | Significato |
|---|---|---|
| `SPACEAL_INPUT_MODE` | `radio` | `radio` = razzo vero, `demo` = lancio simulato |
| `SPACEAL_RADIO_CHANNEL` | `100` | canale radio (come il firmware v1.3) |
| `SPACEAL_RADIO_ADDRESS` | `ABCDE` | indirizzo della pipe radio |
| `SPACEAL_RADIO_CE_PIN` / `CSN_PIN` | `25` / `0` | collegamento del modulo nRF24L01 |
| `SPACEAL_PIN_AVVIA` / `PAUSA` / `RESET` / `REFRESH` | `2` / `3` / `4` / `5` | pulsanti fisici (GPIO BCM) |
| `SPACEAL_SCHERMO_INTERO` | `0` | `1` = schermo intero alla risoluzione del display |
| `SPACEAL_RISOLUZIONE` | `1024x600` | dimensione della finestra quando non è a schermo intero |
| `SPACEAL_FPS` | `25` | fotogrammi al secondo (più bassi = meno CPU) |
| `SPACEAL_CURSORE` | `1` in finestra, `0` a schermo intero | mostra il puntatore del mouse |
| `SPACEAL_SPLASH_S` | `2` | durata della schermata con il logo all'avvio |
| `SPACEAL_CARTELLA_LANCI` | `lanci/` | dove salvare lo storico dei lanci e i CSV |
| `SPACEAL_DEMO_PERDI_PARACADUTE` | `0` | `1` = nella demo il pacchetto `paracadute = 1` va perso, per provare il rilevamento da terra |

Sul Raspberry queste impostazioni si cambiano nelle righe `Environment=` di
`/etc/systemd/system/spaceal-schermo.service`.

## Personalizzare la grafica

- **Colori:** sono tutti in cima a `schermo.py` (`SFONDO`, `ACCENTO`, `VERDE`…).
- **Logo di avvio:** `assets/logo.png`, un PNG con sfondo trasparente. Si può
  sostituire con un'altra immagine trasparente; se manca, compare la scritta "SPACE AL".
- **Font:** metti un file `.ttf` in `assets/font.ttf` (per esempio
  [Orbitron](https://fonts.google.com/specimen/Orbitron)) e viene usato ovunque.
- **Disposizione:** è calcolata in `_calcola_layout()` in proporzione allo
  schermo, quindi funziona a 1024×600, a 1280×800 e a qualsiasi altra risoluzione.

## Differenze rispetto alla dashboard Dash

- Riceve la radio nel formato del firmware v1.3; non c'è più il modo seriale USB.
- Il grafico disegna l'**altitudine** in metri (non il pitch) e c'è anche l'accelerazione.
- Pitch e roll compaiono in un orizzonte artificiale.
- I dati vengono letti in un thread separato, così la grafica non si blocca
  mentre aspetta la radio. Se la radio manca o non risponde, lo schermo mostra
  "NON COLLEGATA" e riprova ogni 3 s.
- I pulsanti fisici scattano solo quando vengono premuti: tenerli giù non ripete
  l'azione. Hanno anche il pull-up interno attivo, così i GPIO 4 e 5 non leggono
  valori casuali.
- Il pulsante **Refresh** (GPIO5) è diventato **STORICO** e mostra o nasconde i
  lanci precedenti. Il pulsante **CSV** c'è solo a schermo.
- Lo storico dei lanci è salvato su disco e si può esportare in CSV.
