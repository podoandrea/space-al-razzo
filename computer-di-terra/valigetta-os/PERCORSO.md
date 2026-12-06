# Percorso — Valigetta OS

Diario dell'esperimento: far partire la stazione di terra all'accensione del
Raspberry Pi come se fosse un sistema operativo, con grafiche fatte da noi.
Segna le tappe completate con `[x]` e scrivi nel diario cosa è successo.

**Hardware:** Raspberry Pi 2 Model B (1 GB) · display LCD 10.1" HDMI con
touchscreen USB · radio nRF24L01 · 4 pulsanti su GPIO 2/3/4/5.

---

## Perché pygame e non la dashboard Dash

La dashboard attuale (`computer-di-terra/src/app.py`) è una pagina web. Per
farla partire all'accensione servirebbero il desktop e Chromium in kiosk:
Chromium da solo occupa circa 300–400 MB di RAM e Plotly va a scatti sulla CPU
da 900 MHz del Pi 2. Con pygame su Raspberry Pi OS Lite non ci sono né desktop
né browser: il programma disegna direttamente sullo schermo e usa poca RAM.

---

## Tappe

### Tappa 1 — Schermo funzionante sul PC ✅
- [x] `schermo.py` con grafico dell'altitudine, cronometro, orizzonte artificiale, paracadute
- [x] Pulsanti touch AVVIA / PAUSA / RESET / STORICO
- [x] Sorgente `demo` con un lancio simulato
- [x] La grafica si adatta alla risoluzione (provata a 1024×600 e 1280×800)
- [x] Senza sorgente dati il programma non si chiude: mostra "NON COLLEGATA" e riprova

### Tappa 2 — Raspberry Pi OS Lite sul Pi 2
- [x] Scrivere Raspberry Pi OS Lite (32-bit) sulla microSD con Raspberry Pi Imager
- [x] Primo avvio, accesso in SSH
- [x] Verificare che il display 10.1" si veda (console di testo su HDMI)
- [ ] Annotare la risoluzione reale del display: `cat /sys/class/drm/card*-HDMI-A-1/modes`

### Tappa 3 — Il programma gira sul Pi
- [x] Copiare il repository sul Pi e lanciare `bash sistema/installa.sh`
- [ ] Prova a mano in modalità demo:
      `SDL_VIDEODRIVER=kmsdrm SPACEAL_SCHERMO_INTERO=1 SPACEAL_INPUT_MODE=demo .venv/bin/python src/schermo.py`
- [ ] Il touch funziona sui pulsanti a schermo
- [ ] Il movimento è fluido (se scatta, abbassare `SPACEAL_FPS` a 15–20)
- [ ] Controllare RAM e CPU con `htop` mentre gira

### Tappa 4 — Avvio automatico
- [x] `sudo reboot` → parte da solo lo schermo SPACE AL
- [ ] Misurare il tempo dall'accensione alla schermata
- [ ] Se il programma va in crash, systemd lo riavvia da solo dopo 2 s (provare con `sudo pkill -f schermo.py`)

### Tappa 5 — Avvio "pulito" come un vero OS
Nascondere arcobaleno, lamponi e testo di Linux durante l'avvio.

- [ ] In `/boot/firmware/config.txt` aggiungere in fondo:
      ```
      disable_splash=1
      ```
- [ ] In `/boot/firmware/cmdline.txt` (è **una sola riga**: non andare a capo)
      sostituire `console=tty1` con `console=tty3` e aggiungere in fondo:
      ```
      quiet loglevel=3 logo.nologo vt.global_cursor_default=0 consoleblank=0
      ```
- [x] Logo SPACE AL senza sfondo nella schermata di caricamento del programma (`assets/logo.png`)
- [ ] Lo stesso logo anche durante il caricamento di Linux (Plymouth con un tema nostro)

### Tappa 6 — Dati veri dal razzo (solo radio)
- [x] Ricezione allineata al firmware v1.3: canale 100, `ABCDE`, 250 kbps, struct da 20 byte (`radio_v13.py`)
- [x] Demo con pacchetti identici a quelli del razzo, decodificati dallo stesso codice
- [x] Paracadute senza toccare il firmware: la terra rifà la regola del razzo sull'accelerazione
      e se ne accorge anche se il pacchetto `paracadute = 1` va perso (provato in demo)
- [x] Primo collegamento radio razzo → Raspberry riuscito (CE sul GPIO25)
- [ ] Prova con il razzo acceso sul tavolo: inclinandolo devono muoversi pitch e roll
- [ ] Controllare che l'altitudine sia in metri (il razzo manda cm) e lo zero sia giusto
- [ ] Al primo lancio vero: controllare che "rilevato da terra" e il paracadute vero scattino insieme
- [ ] **Firmware:** valutare `RF24_PA_MIN` → `RF24_PA_HIGH`/`MAX` per la portata in volo
- [ ] Pulsanti fisici collegati e funzionanti

### Tappa 7 — Dati dei lanci e CSV
- [x] Grafico dell'accelerazione con il punto di apertura del paracadute
- [x] Storico dei lanci salvato su disco (`lanci/lanci.jsonl`)
- [x] Pulsante CSV: tutti i lanci con giorno, ora e minuti, su chiavetta USB o in `lanci/`
- [ ] Sul Pi: provare il CSV con una chiavetta FAT32 e una exFAT
- [ ] Ora giusta al campo: hotspot del telefono oppure modulo RTC DS3231
      (I2C su GPIO2/GPIO3, ora liberi: i pulsanti sono su 6/13/19/26)

### Idee per dopo
- [ ] Menu iniziale (Telemetria, Storico lanci, Impostazioni, Spegni)
- [ ] Pulsante "Spegni" sicuro (`sudo poweroff`) per non rovinare la microSD
- [ ] Font Orbitron in `assets/font.ttf`
- [ ] Icone e animazioni personalizzate

---

## Comandi utili sul Pi

```bash
sudo systemctl status spaceal-schermo     # sta girando?
journalctl -u spaceal-schermo -f          # messaggi ed errori in diretta
sudo systemctl stop spaceal-schermo       # fermarlo per lavorare
sudo systemctl restart spaceal-schermo    # riavviarlo dopo una modifica
sudo systemctl disable spaceal-schermo    # non farlo più partire all'avvio
```

## Problemi noti e soluzioni

| Problema | Soluzione |
|---|---|
| Lo schermo resta nero | Aggiungi `hdmi_force_hotplug=1` in `config.txt` (succede se il display si accende dopo il Pi) |
| Risoluzione sbagliata o immagine tagliata | Aggiungi in `cmdline.txt` `video=HDMI-A-1:1024x600@60` (oppure la risoluzione reale del display) |
| Il touch non risponde | Verifica che il cavo USB del touch sia collegato al Pi; con `ls /dev/input/` deve comparire un nuovo `event*` |
| Il touch è spostato o invertito | Annotalo qui: si corregge con una calibrazione |
| Schermo "RADIO: NON COLLEGATA" | Il modulo nRF24L01 non risponde: controlla CE=GPIO25 (pin 22), CSN=CE0, SPI attivo (`ls /dev/spidev0.0`) e alimentazione 3,3 V con un condensatore da 10 µF |
| "RADIO: IN ATTESA" con il razzo acceso | Canale, indirizzo o velocità diversi tra razzo e terra, oppure il razzo è troppo lontano con `RF24_PA_MIN` |
| `kmsdrm not available` | In `config.txt` deve esserci `dtoverlay=vc4-kms-v3d` (c'è già di default) |
| CSV: "Errore chiavetta" | Chiavetta non FAT32/exFAT, oppure manca `/etc/sudoers.d/spaceal-chiavetta` (rilancia `installa.sh`). L'errore preciso è in `journalctl -u spaceal-schermo` |
| Data e ora sbagliate nel CSV | Il Pi non ha preso l'ora da internet: vedi Tappa 7 |
| Il display si spegne o sfarfalla | Alimentatore del Pi troppo debole: serve almeno 5 V 2,5 A, meglio alimentare il display a parte |

---

## Diario

| Data | Cosa è stato fatto | Note |
|---|---|---|
| 2026-10-06 | Creata `valigetta-os/`: schermo pygame (os-v0.1), sorgente demo, servizio systemd e installazione | Provato solo sul PC (Windows) con dati simulati. Display 10.1" ancora da provare sul Pi |
| 2026-10-06 | os-v0.2: comunicazione solo radio, nel formato del firmware v1.3; tolto il modo USB; aggiunta l'accelerazione | Decodifica provata sul PC con pacchetti finti identici a quelli del razzo. Con la radio vera ancora da provare |
| 2026-10-06 | Paracadute rilevato anche da terra con la regola del firmware; demo fedele al firmware (pacchetto unico, pausa di 1,5 s, opzione per perderlo) | Firmware non modificato. In demo il paracadute scatta 0,4 s dopo il lancio, a fine spinta: è così che si comporta la regola del firmware |
| 2026-10-06 | os-v0.3: grafico dell'accelerazione con il punto del paracadute, storico dei lanci su disco, pulsante CSV (chiavetta USB o cartella `lanci/`) | Provato sul PC: 2 lanci simulati, RESET, CSV con data e ora. Copia su chiavetta ancora da provare sul Pi |
| 2026-10-06 | Logo SPACE AL nella schermata di caricamento: preso da `space-al/assets/images/logo-spaceal.png` (687 px; il favicon.ico è solo 48 px), sfondo nero reso trasparente | Dissolvenza del logo e barra di caricamento nel blu del logo |
| 2026-10-06 | Creata `valigetta-raspberry/`: cartella autonoma da copiare sul Pi (solo codice + README). `installa.sh` ora configura anche l'avvio pulito, con copia degli originali | Provata copiandola fuori dal repository: parte da sola, salva lanci e CSV. Da installare sul Pi |
| 2026-10-08 | **Installata `valigetta-raspberry/` sul Pi 2** (utente `andrea`, IP 192.168.1.85): copia con `scp`, `installa.sh`, riavvio | Funziona: all'accensione compaiono il logo e poi l'interfaccia. Era installato Raspberry Pi OS **con desktop** (32-bit): disattivato con `systemctl set-default multi-user.target`. Attenzione: a `scp` serve `:~` dopo l'indirizzo, altrimenti copia sul PC |
| 2026-10-08 | **Prima ricezione radio dal razzo vero.** Problema: `RADIO: IN ATTESA` e `TX=FAIL` sul razzo. Con `prova_radio.py`: chip ok, impostazioni identiche, ma nessun segnale | Causa: il filo CE del modulo è sul **GPIO25 (pin fisico 22)**, il codice usava il GPIO22. Ora il GPIO25 è il predefinito. BMP180 non collegato: l'altitudine del razzo per ora è senza senso (~30 km) |
| 2026-10-10 | Pulsanti fisici spostati su GPIO 6/13/19/26 (pin 31/33/35/37, GND in comune sul 39) in `valigetta-raspberry/`; aggiunto antirimbalzo di 0,3 s | GPIO 2 e 3 ora liberi per un eventuale RTC DS3231 (I2C). Ordine assunto: AVVIA, PAUSA, RESET, STORICO dall'alto in basso |
| 2026-10-11 | **Firmware v1.4**: MPU6050 a ±16 g (prima saturava a 2 g in spinta) e campo `stato` (MPU/BMP ok) nel pacchetto da 24 byte; compilato per Nano Every. **Valigetta os-v0.4**: checklist pre-lancio (tasto C o tocco su "RADIO"), mini centrale meteo (BME280, anemometro, banderuola, pressione bottiglia via ADS1115), meteo nel CSV | Provato sul PC in demo e in modalità radio senza modulo. Da caricare: firmware sull'Arduino e valigetta sul Pi tramite microSD (lo script ora attiva anche l'I2C) |
| 2026-10-11 | Valigetta usabile solo con la tastiera: A/P/R/S/E per i pulsanti (lettera disegnata su ogni pulsante), C checklist; nella checklist frecce + SPAZIO/INVIO o tasti 1-5 per le spunte. ESC sul Pi chiude solo la checklist | Provato sul PC simulando i tasti nel ciclo vero del programma |
| 2026-10-11 | Tolti i tasti A/P/R/S: AVVIA, PAUSA, RESET e STORICO solo dai pulsanti fisici (o touch). Dalla tastiera restano E (CSV) e C (checklist) | Richiesta di Andrea |
| 2026-10-11 | Modelli 3D in `stampe-3d/` creati in Fusion (server MCP locale, porta 27182): porta-pinne in pezzo unico e **porta-pinne modulare** con guide a T, pinne sostituibili e spina di filamento; foro con circonferenza interna 280 mm (cola Conad 1,5 L); anelli di prova | Verificato in Fusion: operazioni senza errori, pinne senza compenetrazioni, linguetta a filo per stampa senza supporti. Manicotto 29 g + 3 pinne da 16 g |
| 2026-10-11 | **Firmware v1.5**: MS5611 (GY-63) letto senza librerie, paracadute all'apogeo (1 m sotto il massimo, sicurezza a 6 s), nessun delay, segnale paracadute che resta a 1, stabilizzazione solo dopo il lancio. Valigetta: riconosce la v1.5, "APERTO ALL'APOGEO", checklist con "Stato del razzo" e altimetro MS5611; demo come la v1.5 | Compilato per Nano Every (37%), calcolo della pressione verificato con l'esempio del datasheet. Da caricare sul razzo e da provare in volo |
| 2026-10-14 | Meteo spento per ora (`SPACEAL_METEO=0`). Checklist: controlli manuali modificabili dalla tastiera (N aggiunge, CANC due volte elimina, 1-9 spunta, lista che scorre), salvati in `lanci/controlli_manuali.json` | Provato sul PC simulando i tasti; da caricare sul Pi via microSD |
| 2026-10-20 | **Nuovo sgancio del paracadute** (`stampe-3d/sgancio_paracadute/`), disegnato in Fusion: baia al posto dei moduli A e B, molla + pistone, ogiva chiusa trattenuta da un cordino su un perno che il servo sfila. Misure degli incastri ricavate dai modelli del sito (innesto 80/74 mm). Firmware: angoli `PERNO_CHIUSO`/`PERNO_APERTO` | Verificato in Fusion: niente compenetrazioni, perno libero nelle guide. Da stampare e provare sul banco con la molla |
| 2026-10-21 | Sgancio del paracadute **semplificato**: servo sul bordo della baia, la squadretta aggancia un dente dell'ogiva; tolti cordino di ritenuta, perno, fondo separato e pistone. Da ~260 a ~157 g. Firmware: angoli `OGIVA_BLOCCATA`/`OGIVA_LIBERA` | Verificato in Fusion (blocco, sblocco, corsa della squadretta, niente oltre i 90 mm). Da fare: comando di chiusura dalla valigetta |
| 2026-10-21 | Sgancio **compatto**: baia 88 mm + ogiva 105 mm (da 230 a 193 mm), vano chiuso del servo con passaggio dei fili, chiave di allineamento dell'ogiva, smussi d'invito. Circa 152 g | Verificato in Fusion (blocco/sblocco, corsa, chiave, niente oltre i 90 mm). Da stampare e provare |
| 2026-10-21 | Sgancio: **tre molline Ø 8 mm in alto**, alla quota del servo, che spingono direttamente l'ogiva su tre appoggi a 120°; tolti piattello e molla centrale; baia da 88 a 72 mm (totale 177 mm, circa 141 g). Animazione 3D aggiornata | Verificato in Fusion, molle comprese. Da stampare e provare |
| 2026-10-21 | Sgancio: **ogiva più corta, da 105 a 75 mm** (L/D circa 0,85): totale 147 mm, circa 130 g (ogiva da 63 a 52 g). Animazione 3D dettagliata (servo, fili, molline, estrazione e apertura del paracadute, primi piani) | Verificato in Fusion: nessuna compenetrazione, blocco/sblocco e corsa della squadretta ok. Da stampare e provare |
| 2026-10-21 | Sgancio: **molla stampata in un pezzo unico** (corona + tre lamine in PETG, ~4 g) al posto delle tre molle d'acciaio; il servo esce dal modello (vano per il 9G tipo SG90 Binghe, 23 × 12 mm). Controllo aerodinamico (Barrowman, stime): ogiva 75 mm non cambia stabilità né resistenza; margine a vuoto circa 0,7 calibri, basso | Verificato in Fusion: molla in un pezzo, nessun urto, pattini sotto i pioli, blocco/sblocco ok. Consigliato: pinne più grandi (sporgenza 100 mm) o 4 pinne e prova dello spago |
| 2026-10-21 | Sgancio: **gancio passivo a cerniera** dal lato opposto al servo (dente fisso nella baia + tasca nella spalla, al posto della chiave). Prima l'ogiva era tenuta in un punto solo e dal lato opposto si poteva alzare. La tasca e gli scarichi sono ricavati simulando in Fusion la rotazione sulla cerniera (0–28°, ogni 0,5°) | Verificato: trattenuta dritta e dal lato del gancio, apertura senza urti fino a 30°, il gancio la libera da circa 11°, lock della squadretta invariato |
| 2026-10-23 | Sgancio: la baia ora si **avvita sul modulo C**. In "razzo 12 v15" il codolo in cima al modulo C è filettato (M80x6, alto 10 mm) e il modulo D ha la femmina M80x6 6H: stessa femmina, modellata, nel manicotto della baia (in "nuova orgiva v1" e nello script). Foro dei fili spostato dentro il codolo (Ø 60) con passaggio nella parete del vano | Verificato in Fusion con il codolo vero del modulo C: si avvita fino a battuta senza urti lungo tutta l'elica |
| 2026-10-23 | Razzo ricostruito in un documento Fusion nuovo (moduli D e C, sportello, baia, ogiva, molla; vecchi A e B importati ma spenti). Foro spina Ø 2,5 radiale nel manicotto della baia, uguale a quello tra C e D | Verificato: il foro della baia è sullo stesso asse di quello del codolo del modulo C |
| 2026-10-23 | Baia: sede per la testa della vite (Ø 6 mm, profonda 4 mm) sul foro da 2,5, uguale al modulo D | Aggiunta in "nuova orgiva v1", nel razzo ricostruito e nello script |
| 2026-10-23 | Molla stampata: fori dei perni spostati da r 41,55 a r 38,5 (prima restavano ~0,05 mm di materiale ai lati del foro), linguette allargate da ±4,5° a ±6°; perni delle colonnine della baia spostati uguale | Ora ~2,5-3,5 mm di materiale attorno a ogni foro. Verificato: molla in un pezzo, nessun urto con la baia, pattini invariati. Aggiornati nuova orgiva v1, razzo ricostruito, script e STL |
| 2026-10-23 | Baia: passaggio dei fili del servo più grande (asola 8 × 13 mm nel fondo, apertura 8,5 × 9 mm nella parete del vano): ci passa il connettore | Dentro il foro Ø 60 del codolo del modulo C, lontano dalla parete del vano. Aggiornati nuova orgiva v1, razzo ricostruito, script e STL |
| 2026-10-23 | Passaggio dei fili spostato sul **lato corto** del vano (faccia dell'SG90 lontana dall'albero, da cui esce il cavo): apertura 8,2 × 9 mm nella parete corta, asola 8 × 13 mm nel fondo lì accanto; parete lunga richiusa | Asola dentro il foro Ø 60 del codolo (r max ~26 mm). Aggiornati nuova orgiva v1, razzo ricostruito, script e STL |
| 2026-10-24 | **Firmware v1.6 + valigetta os-v0.5**: l'ogiva si blocca (B B) e si libera (L L) dalla valigetta; il comando viaggia nell'ACK della radio (payload dinamici su tutti e due i lati), resta in coda 2 s, il razzo lo esegue una volta (sequenza) e rifiuta il blocco dopo il lancio o sopra 3 m. All'accensione l'ogiva è LIBERA. Apogeo dall'**accelerometro** (velocità = integrale dell'accelerazione lungo l'asse misurato in rampa) con l'**altimetro come ridondanza** e il tempo di sicurezza; se l'MPU6050 satura (>16 g) decide l'altimetro. Nuovi bit di stato: ogiva libera, apogeo da accelerometro, accelerometro saturo | Firmware compilato per Nano Every (42%). Valigetta provata sul PC in demo: comandi, riga OGIVA, checklist "Ogiva", apertura "APOGEO (ACCEL.)". Da caricare insieme: un razzo v1.5 con la valigetta nuova non si riceve (SPACEAL_RADIO_COMANDI=0) |
