# SPACE AL — Valigetta per Raspberry Pi

Interfaccia a schermo intero della stazione di terra SPACE AL. Accendi il
Raspberry Pi: compare il logo, poi la schermata di telemetria del razzo, senza
desktop e senza browser.

- Riceve il razzo **via radio nRF24L01** (firmware del razzo **v1.6**) e gli manda i comandi per
  **bloccare e liberare l'ogiva** (tasti **B** e **L**).
- Grafici di **altitudine** e **accelerazione**, con il punto di apertura del paracadute.
- Cronometro, assetto (pitch e roll), stato del paracadute.
- **Checklist pre-lancio**: controlla razzo e valigetta, più i tuoi controlli
  manuali che aggiungi e togli dalla tastiera (tasto **C**).
- Storico dei lanci salvato su disco ed esportazione **CSV** su chiavetta USB.
- *In preparazione:* mini centrale meteo (vento, temperatura, pressione della
  bottiglia), già scritta ma **spenta** finché non ci sono i sensori.
- Comandi dal **touchscreen**, dalla tastiera o dai pulsanti fisici.

Hardware: Raspberry Pi 2 (1 GB o più), display HDMI con touch USB (provato per
1024×600 e 1280×800), modulo radio nRF24L01.

## Contenuto

| File | Cosa fa |
|---|---|
| `installa.sh` | installa tutto e attiva l'avvio automatico |
| `spaceal-schermo.service` | servizio che avvia l'interfaccia all'accensione (lo usa `installa.sh`) |
| `src/schermo.py` | **il programma**: grafica, touch, pulsanti |
| `src/radio_v13.py` | ricezione radio (firmware v1.3-v1.6), comandi all'ogiva e rilevamento del paracadute |
| `src/checklist.py` | controlli della checklist pre-lancio |
| `src/meteo.py` | centrale meteo (spenta per ora): BME280, anemometro, banderuola, pressione bottiglia |
| `src/lanci.py` | storico dei lanci e file CSV |
| `src/chiavetta.py` | copia del CSV sulla chiavetta USB |
| `src/sorgente_demo.py` | lancio simulato, per le prove senza razzo |
| `src/state.py` | cronometro e stato del volo |
| `src/gpio_compat.py` | pulsanti fisici (su PC li simula) |
| `assets/logo.png` | logo della schermata di avvio |

---

## Installazione

### 1. Prepara la microSD

Sul PC apri **Raspberry Pi Imager** (raspberrypi.com/software) e scegli:

- **Dispositivo:** Raspberry Pi 2
- **Sistema operativo:** *Raspberry Pi OS (other)* → **Raspberry Pi OS Lite (32-bit)**
- **Scheda:** la tua microSD

Quando chiede *"Vuoi applicare impostazioni personalizzate?"* scegli **Modifica impostazioni**:

- **Hostname:** `spaceal`
- **Nome utente e password:** a scelta (per esempio `andrea`)
- **Wi-Fi:** nome e password della rete di casa
- **Fuso orario:** Europe/Rome
- Scheda **Servizi:** attiva **SSH** con autenticazione tramite password

Scrivi la scheda, mettila nel Raspberry, collega il display e accendi.
Il primo avvio richiede qualche minuto.

### 2. Copia la cartella sul Raspberry

Dal PC, apri PowerShell **nella cartella che contiene `valigetta-raspberry`**:

```powershell
scp -r valigetta-raspberry andrea@spaceal.local:~
```

Usa il tuo nome utente al posto di `andrea`. Alla prima connessione rispondi
`yes`, poi inserisci la password.

### 3. Installa

Collegati al Raspberry:

```powershell
ssh andrea@spaceal.local
```

Poi, sul Raspberry:

```bash
cd ~/valigetta-raspberry
sed -i 's/\r$//' installa.sh spaceal-schermo.service
bash installa.sh
sudo reboot
```

Il comando `sed` serve nel caso i file siano stati modificati su Windows.
L'installazione richiede da 10 a 30 minuti sul Pi 2: la parte più lenta è la
libreria della radio. Al riavvio parte da sola l'interfaccia SPACE AL.

### Cosa fa `installa.sh`

1. installa pygame, la libreria della radio (`pyrf24`) e quella dei GPIO;
2. attiva SPI per la radio e I2C per i sensori meteo;
3. dà al programma il permesso di montare la chiavetta USB, solo su `/mnt/chiavetta`;
4. rende l'avvio pulito: niente arcobaleno, lamponi e scritte di Linux.
   Gli originali vengono salvati come `config.txt.prima-spaceal` e
   `cmdline.txt.prima-spaceal` in `/boot/firmware/`;
5. crea il servizio `spaceal-schermo`, che avvia l'interfaccia a ogni accensione
   e la riavvia da solo dopo 2 secondi se si chiude per un errore.

---

## Uso

| Pulsante | Tastiera | GPIO | Pin fisico | Azione |
|---|---|---|---|---|
| **AVVIA** | — | 6 | 31 | avvia cronometro e registrazione del lancio |
| **PAUSA** | — | 13 | 33 | ferma il cronometro |
| **RESET** | — | 19 | 35 | archivia il lancio (salvato su disco) e azzera |
| **STORICO** | — | 26 | 37 | mostra o nasconde gli ultimi 4 lanci nei grafici |
| **CSV** | **E** | — | — | salva tutti i lanci in un file CSV |
| checklist | **C** | — | — | apre e chiude la checklist pre-lancio |
| ogiva | **B** due volte | — | — | **blocca** l'ogiva (solo prima del lancio) |
| ogiva | **L** due volte | — | — | **libera** l'ogiva (in volo apre il paracadute) |

AVVIA, PAUSA, RESET e STORICO si comandano con i **pulsanti fisici** (o il
touchscreen); dalla tastiera si usano **E** (CSV), **C** (checklist) e **B** / **L**
(ogiva). B e L vanno premuti **due volte entro 3 s**: la prima pressione chiede conferma.

I pulsanti fisici vanno collegati tra il loro GPIO e il **GND in comune (pin
fisico 39)**. La resistenza di pull-up è già attiva nel Raspberry, quindi non
servono resistenze esterne. Se un pulsante fa l'azione di un altro, cambia i pin
con le variabili `SPACEAL_PIN_*` (vedi sotto).

**Collegamento radio nRF24L01:** CE → **GPIO25 (pin fisico 22)**, CSN → CE0 (GPIO8), SCK/MOSI/MISO →
GPIO11/10/9, VCC → **3,3 V**. È consigliato un condensatore da 10 µF tra VCC e GND.

**Ogiva (firmware v1.6):** il razzo si accende con l'ogiva **libera** (servo aperto),
così la si monta; poi si blocca con **B B**. Sopra l'indicatore del paracadute c'è la
riga **OGIVA BLOCCATA / OGIVA LIBERA**, letta dal razzo, e la checklist dà errore
finché l'ogiva non è bloccata. Il comando viaggia nella risposta automatica della
radio a ogni pacchetto del razzo e resta in coda 2 s; il razzo lo esegue una volta
sola e **rifiuta il blocco dopo il lancio**.

**Paracadute:** l'indicatore diventa verde quando il razzo lo segnala. Con il
firmware **v1.6** il razzo lo apre all'apogeo visto dall'**accelerometro**
("APERTO ALL'APOGEO (ACCEL.)") oppure, come ridondanza, dall'**altimetro**
("APERTO ALL'APOGEO (ALTIMETRO)"); con la v1.5 solo dall'altimetro. Con i firmware vecchi (v1.3/v1.4), se il pacchetto va perso la
stazione di terra lo rileva dall'accelerazione e scrive **"APERTO (rilevato da terra)"**.

### Checklist pre-lancio

Premi **C** sulla tastiera, oppure tocca la scritta **"RADIO: …"** in alto a
destra. Si apre la checklist; si chiude con **C**, **ESC** o il pulsante **CHIUDI**.

Con la tastiera, dentro la checklist:

| Tasto | Azione |
|---|---|
| **frecce ↑ ↓** (o TAB) | scelgono il controllo manuale (riquadro azzurro); se sono tanti, la lista scorre |
| **SPAZIO** o **INVIO** | spuntano o tolgono la spunta alla voce scelta |
| **1 – 9** (anche dal tastierino numerico) | spuntano direttamente la voce con quel numero |
| **N** | **aggiunge un controllo**: scrivi il testo (max 40 caratteri), **INVIO** salva, **ESC** annulla |
| **CANC** due volte | **elimina** il controllo scelto (al primo CANC la riga diventa rossa e chiede conferma) |
| **C** o **ESC** | chiudono la checklist |

La lista dei controlli manuali si salva in `lanci/controlli_manuali.json` e
resta anche dopo lo spegnimento. Le **spunte** invece si azzerano a ogni RESET.
Mentre la checklist è aperta, E non agisce.

- **Razzo** (automatici, dalla telemetria): collegamento radio e pacchetti al
  secondo, versione del firmware, **stato del razzo** (con la v1.5: rosso se ha
  già rilevato un lancio, quindi va riacceso in rampa), MPU6050, accelerazione a
  riposo (circa 1 g), sensori non bloccati, altimetro (MS5611 o BMP180),
  altitudine vicina a zero, assetto, paracadute chiuso.
  Dalla v1.4 il razzo dice esplicitamente se i sensori rispondono; con la v1.3 il
  controllo è stimato dai valori.
- **Valigetta** (automatici): chiavetta USB inserita, ora sincronizzata (con il
  meteo acceso anche vento, pressione della bottiglia e meteo).
- **Controlli manuali** (da spuntare con la tastiera o toccandoli): di partenza
  paracadute ripiegato, batteria carica, bottiglia riempita, rampa e area libere,
  persone a distanza. **Puoi aggiungerne e toglierne quanti vuoi** (vedi sotto).
  Le spunte si azzerano a ogni **RESET**, cioè a ogni nuovo lancio.

In fondo compare **PRONTO AL LANCIO** (verde) solo senza errori e con tutte le
spunte. Verde = ok, giallo = da guardare, rosso = da risolvere, grigio = sensore
non installato.

La valigetta riceve soltanto (la radio va dal razzo a terra): la checklist non
comanda il razzo, controlla quello che il razzo trasmette.

### Centrale meteo (in preparazione, spenta)

È già scritta ma **spenta**: per accenderla, quando i sensori ci saranno, metti
`Environment=SPACEAL_METEO=1` nel servizio. Tutti i sensori sono facoltativi: quello che manca compare come **N/D**. I
valori principali appaiono anche nella barra in alto (vento, bottiglia,
temperatura).

| Sensore | Misura | Collegamento al Raspberry |
|---|---|---|
| **BME280** (I2C) | temperatura, umidità, pressione dell'aria | VCC → 3,3 V (pin 1), GND, SDA → pin 3, SCL → pin 5 |
| **ADS1115** (I2C, indirizzo 0x48) | convertitore per i sensori analogici | VCC → 3,3 V, GND, SDA → pin 3, SCL → pin 5 (in parallelo al BME280) |
| **Sensore di pressione** 0,5–4,5 V, 0–1,2 MPa, filetto G1/4 | pressione della bottiglia | rosso → 5 V (pin 2), nero → GND, giallo → **partitore 10 kΩ / 20 kΩ** → ADS1115 **A0** |
| **Anemometro** a coppette (contatto reed) | velocità del vento e raffiche | un filo al **GPIO16 (pin 36)**, l'altro a GND. Poi metti `SPACEAL_ANEMOMETRO=1` nel servizio |
| **Banderuola** (stesso kit) | direzione del vento | un filo a ADS1115 **A1** con una resistenza da **10 kΩ verso 3,3 V**, l'altro a GND |

Il partitore serve perché il sensore di pressione arriva a 4,5 V e l'ADS1115
alimentato a 3,3 V non può leggere più di 3,3 V: la resistenza da 10 kΩ va tra il
filo giallo e A0, quella da 20 kΩ tra A0 e GND (4,5 V diventano 3,0 V).
L'anemometro e la banderuola sono quelli dei kit tipo **SparkFun SEN-15901**
o **Misol WH-SP-WD** (1 impulso al secondo = 2,4 km/h).

Il sensore della bottiglia si avvita sul **tubo dell'aria della rampa**, tra la
pompa e la bottiglia: misura la pressione con cui lanci. Con la bottiglia
collegata la pressione è la stessa.

Soglie predefinite (modificabili, vedi sotto): vento **giallo da 15 km/h,
rosso da 25 km/h**; bottiglia **rossa oltre 7 bar**. Sono valori indicativi:
le regole di sicurezza le decidi tu in base alla bottiglia e al campo.

### File CSV

- Premi **CSV** con una chiavetta USB inserita (FAT32 o exFAT). Il file, per
  esempio `lanci_2026-10-06_15-42.csv`, viene copiato sulla chiavetta. Si può
  togliere quando compare il messaggio verde in alto.
- Senza chiavetta il file resta in `~/valigetta-raspberry/lanci/`. Per copiarlo
  sul PC:
  ```powershell
  scp andrea@spaceal.local:valigetta-raspberry/lanci/*.csv .
  ```
- Ogni riga riporta lancio, **giorno, ora e minuti** di inizio, tempo, altitudine,
  accelerazione, pitch, roll e paracadute (con il meteo acceso anche le
  condizioni del lancio). Il file usa `;` come separatore e la virgola decimale,
  quindi si apre direttamente con Excel.
- Premi **RESET** prima di spegnere: il lancio in corso viene salvato solo al RESET.

**Ora giusta:** il Raspberry Pi 2 non ha un orologio a batteria e prende l'ora
da internet. Al campo collegalo all'hotspot del telefono, altrimenti data e ora
nel CSV saranno sbagliate. In alternativa serve un modulo RTC DS3231.

---

## Comandi utili (via SSH)

```bash
sudo systemctl status spaceal-schermo     # sta girando?
journalctl -u spaceal-schermo -f          # messaggi ed errori in diretta
sudo systemctl stop spaceal-schermo       # fermalo per lavorare sul Pi
sudo systemctl restart spaceal-schermo    # riavvialo dopo una modifica
```

**Provare senza razzo** (lancio simulato):

```bash
sudo systemctl stop spaceal-schermo
cd ~/valigetta-raspberry
SDL_VIDEODRIVER=kmsdrm SPACEAL_SCHERMO_INTERO=1 SPACEAL_INPUT_MODE=demo .venv/bin/python src/schermo.py
```

Esci con **Ctrl+C**, poi `sudo systemctl start spaceal-schermo`.

**Cambiare impostazioni:** modifica le righe `Environment=` con
`sudo nano /etc/systemd/system/spaceal-schermo.service`, poi
`sudo systemctl daemon-reload && sudo systemctl restart spaceal-schermo`.

| Variabile | Default | Significato |
|---|---|---|
| `SPACEAL_INPUT_MODE` | `radio` | `radio` = razzo vero, `demo` = lancio simulato |
| `SPACEAL_RADIO_CHANNEL` | `100` | canale radio (come il firmware) |
| `SPACEAL_RADIO_ADDRESS` | `ABCDE` | indirizzo radio |
| `SPACEAL_RADIO_CE_PIN` / `CSN_PIN` | `25` / `0` | collegamento della radio |
| `SPACEAL_RADIO_COMANDI` | `1` | `1` = comandi all'ogiva (firmware v1.6); `0` = protocollo della v1.5 (con un razzo v1.5 va messo a 0, altrimenti non si ricevono i dati) |
| `SPACEAL_PIN_AVVIA` / `PAUSA` / `RESET` / `STORICO` | `6` / `13` / `19` / `26` | pulsanti fisici (GPIO) |
| `SPACEAL_FPS` | `25` | fotogrammi al secondo (più bassi = meno CPU) |
| `SPACEAL_SPLASH_S` | `2` | durata della schermata con il logo |
| `SPACEAL_CARTELLA_LANCI` | `lanci/` | dove salvare storico e CSV |
| `SPACEAL_METEO` | `0` | `1` = accende la centrale meteo |
| `SPACEAL_ANEMOMETRO` | `0` | `1` = anemometro collegato al GPIO16 (solo con il meteo acceso) |
| `SPACEAL_PIN_ANEMOMETRO` | `16` | GPIO dell'anemometro |
| `SPACEAL_VENTO_ATTENZIONE` / `STOP` | `15` / `25` | soglie del vento in km/h (giallo / rosso) |
| `SPACEAL_BOTTIGLIA_MAX_BAR` | `7` | pressione massima della bottiglia (rosso oltre) |
| `SPACEAL_BOTTIGLIA_FONDOSCALA_BAR` | `12` | fondo scala del sensore (1,2 MPa = 12 bar) |

**Aggiornare il programma:** ricopia la cartella dal PC con `scp` (come al
punto 2), poi `sudo systemctl restart spaceal-schermo`. I lanci in `lanci/` non
vengono toccati.

**Disattivare l'avvio automatico:**

```bash
sudo systemctl disable --now spaceal-schermo
sudo systemctl start getty@tty1     # torna la console di login sullo schermo
```

Per riavere le scritte di avvio di Linux, rimetti gli originali:

```bash
sudo cp /boot/firmware/config.txt.prima-spaceal /boot/firmware/config.txt
sudo cp /boot/firmware/cmdline.txt.prima-spaceal /boot/firmware/cmdline.txt
```

---

## Problemi

| Problema | Soluzione |
|---|---|
| `spaceal.local` non trovato | Aspetta 2–3 minuti dopo l'accensione. Se ancora niente, usa l'indirizzo IP del Raspberry (lo trovi nella pagina del router) |
| Schermo nero dopo il riavvio | `journalctl -u spaceal-schermo -n 50` per vedere l'errore |
| Risoluzione sbagliata o immagine tagliata | Aggiungi `video=HDMI-A-1:1024x600@60` in fondo a `/boot/firmware/cmdline.txt`, sulla stessa riga, con la risoluzione reale del display |
| Il touch non risponde | Il cavo USB del touch deve essere collegato al Raspberry |
| "RADIO: NON COLLEGATA" | La radio non risponde: controlla i collegamenti e che esista `/dev/spidev0.0` |
| "RADIO: IN ATTESA" con il razzo acceso | Razzo troppo lontano, oppure canale o indirizzo diversi da quelli del firmware |
| "Errore chiavetta" | Chiavetta non FAT32/exFAT. L'errore preciso è in `journalctl -u spaceal-schermo` |
| Meteo sempre "N/D" con i sensori collegati | I2C non attivo (`ls /dev/i2c-1` deve esistere) o fili SDA/SCL invertiti. `journalctl -u spaceal-schermo` dice quale sensore non è stato trovato |
| Il display sfarfalla o si spegne | Alimentatore troppo debole: serve almeno 5 V 2,5 A |
