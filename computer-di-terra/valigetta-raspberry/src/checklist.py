"""
checklist.py
------------
Controlli pre-lancio: cosa e' pronto e cosa no, prima di lanciare.

I controlli del razzo si basano sulla telemetria: dalla v1.4 il razzo
dice esplicitamente se i sensori rispondono (campo "stato"); con la v1.3
lo si stima dai valori ricevuti. Dalla v1.6 dice anche se l'ogiva e'
bloccata, e la valigetta la puo' bloccare (B) o liberare (L).

Ogni voce ha un livello: "ok", "attenzione", "errore" oppure "nd"
(non disponibile, per esempio un sensore non installato).
"""

import json
import os
import subprocess
import sys
import time

import meteo
from radio_v13 import (STATO_BMP_OK, STATO_LANCIO, STATO_MPU_OK, STATO_OGIVA_LIBERA,
                       versione_firmware)

# Controlli manuali di partenza: dalla checklist si aggiungono e tolgono
# con la tastiera (N e CANC) e la lista si salva in controlli_manuali.json
CONTROLLI_PREDEFINITI = [
    "Paracadute ripiegato e inserito",
    "Batteria del razzo carica",
    "Bottiglia riempita al livello giusto",
    "Rampa stabile e area di lancio libera",
    "Persone a distanza di sicurezza",
]
NOME_FILE_CONTROLLI = "controlli_manuali.json"
MAX_CARATTERI = 40


def carica_controlli(cartella):
    """La lista dei controlli manuali salvata; quella di partenza se non c'e'."""
    try:
        with open(os.path.join(cartella, NOME_FILE_CONTROLLI), encoding="utf-8") as f:
            lista = json.load(f)
        if isinstance(lista, list) and all(isinstance(v, str) for v in lista):
            return lista
    except (OSError, ValueError):
        pass
    return list(CONTROLLI_PREDEFINITI)


def salva_controlli(cartella, lista):
    os.makedirs(cartella, exist_ok=True)
    percorso = os.path.join(cartella, NOME_FILE_CONTROLLI)
    with open(percorso + ".tmp", "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
    os.replace(percorso + ".tmp", percorso)  # niente file a meta' se si spegne


class Voce:
    def __init__(self, nome, livello, dettaglio=""):
        self.nome = nome
        self.livello = livello
        self.dettaglio = dettaglio


_ora_cache = {"t": -999.0, "ok": True}


def ora_sincronizzata():
    """Sul Raspberry: l'ora e' stata presa da internet (o da un GPS/RTC)?"""
    if not sys.platform.startswith("linux"):
        return True
    if time.monotonic() - _ora_cache["t"] > 30:  # controllo costoso: ogni 30 s
        try:
            r = subprocess.run(
                ["timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                capture_output=True, text=True, timeout=3,
            )
            _ora_cache["ok"] = r.stdout.strip() == "yes"
        except (OSError, subprocess.SubprocessError):
            _ora_cache["ok"] = True  # non si puo' sapere: non allarmare
        _ora_cache["t"] = time.monotonic()
    return _ora_cache["ok"]


def controlli_razzo(tel, paracadute_aperto):
    dati, ts = tel.leggi()
    adesso = time.monotonic()
    voci = []

    if not tel.collegata:
        voci.append(Voce("Collegamento radio", "errore", "il modulo radio non risponde"))
    elif adesso - ts > 2:
        voci.append(Voce("Collegamento radio", "errore", "nessun pacchetto: razzo acceso?"))
    else:
        al_secondo = tel.pacchetti_al_secondo()
        livello = "ok" if al_secondo >= 3 else "attenzione"
        voci.append(Voce("Collegamento radio", livello, f"{al_secondo:.0f} pacchetti/s"))

    if voci[0].livello == "errore":
        for nome in ("Firmware", "Stato del razzo", "MPU6050 (accelerometro)",
                     "Accelerazione a riposo", "Sensori in movimento", "Altimetro",
                     "Altitudine a terra", "Assetto", "Ogiva", "Paracadute"):
            voci.append(Voce(nome, "nd", "serve il collegamento radio"))
        return voci

    stato = dati.get("stato", 0)
    versione = versione_firmware(stato)
    v14 = versione >= 14
    acc, alt = dati.get("acc", 0.0), dati["alt"]

    if versione >= 16:
        voci.append(Voce("Firmware", "ok", f"v1.{versione - 10}"))
    elif versione == 15:
        voci.append(Voce("Firmware", "attenzione", "v1.5: carica la v1.6 (ogiva dalla valigetta)"))
    elif versione == 14:
        voci.append(Voce("Firmware", "attenzione", "v1.4: paracadute non all'apogeo"))
    else:
        voci.append(Voce("Firmware", "attenzione", "v1.3: carica la v1.5"))

    if versione >= 15:  # il razzo dice se ha gia' visto un lancio
        voci.append(Voce("Stato del razzo", "errore", "lancio gia' rilevato: riaccendilo")
                    if stato & STATO_LANCIO else Voce("Stato del razzo", "ok", "in rampa, pronto"))
    else:
        voci.append(Voce("Stato del razzo", "nd", "serve il firmware v1.5"))

    if v14:
        voci.append(Voce("MPU6050 (accelerometro)", "ok", "risponde") if stato & STATO_MPU_OK
                    else Voce("MPU6050 (accelerometro)", "errore", "non risponde: fili SDA/SCL"))
    else:
        voci.append(Voce("MPU6050 (accelerometro)", "ok" if 0.5 <= acc <= 1.5 else "attenzione",
                         "stimato dai valori"))

    voci.append(Voce("Accelerazione a riposo", "ok" if 0.8 <= acc <= 1.2 else "attenzione",
                     f"{acc:.1f} g (atteso circa 1 g)"))

    voci.append(Voce("Sensori in movimento", "ok", "i valori cambiano") if tel.valori_cambiano()
                else Voce("Sensori in movimento", "attenzione", "valori fermi da 5 s"))

    sensore = "MS5611" if versione >= 15 else "BMP180"
    if v14:
        bmp_ok = bool(stato & STATO_BMP_OK)
        voci.append(Voce("Altimetro", "ok", f"{sensore} trovato") if bmp_ok
                    else Voce("Altimetro", "errore", f"{sensore} non trovato all'accensione"))
    else:
        bmp_ok = abs(alt) < 1000
        voci.append(Voce("Altimetro", "ok" if bmp_ok else "errore",
                         "stimato dai valori" if bmp_ok else "valore impossibile"))
    if bmp_ok:
        voci.append(Voce("Altitudine a terra", "ok" if abs(alt) <= 3 else "attenzione",
                         f"{alt:+.1f} m" + ("" if abs(alt) <= 3 else ": riaccendi in rampa")))
    else:
        voci.append(Voce("Altitudine a terra", "nd", "manca l'altimetro"))

    pitch, roll = dati["y"], dati["x"]
    inclinato = max(abs(pitch), abs(roll)) > 30
    voci.append(Voce("Assetto", "attenzione" if inclinato else "ok",
                     f"pitch {pitch:+.0f}°  roll {roll:+.0f}°"))

    if versione >= 16:
        voci.append(Voce("Ogiva", "errore", "libera: montala e premi B per bloccarla")
                    if stato & STATO_OGIVA_LIBERA else Voce("Ogiva", "ok", "bloccata"))
    else:
        voci.append(Voce("Ogiva", "nd", "stato non trasmesso (serve la v1.6)"))

    voci.append(Voce("Paracadute", "attenzione", "risulta aperto: premi RESET") if paracadute_aperto
                else Voce("Paracadute", "ok", "chiuso"))
    return voci


def controlli_meteo(m):
    voci = []
    livello = meteo.livello_vento(m["vento"])
    if livello is None:
        voci.append(Voce("Vento", "nd", "anemometro non attivo"))
    else:
        dettaglio = f"{m['vento']:.0f} km/h"
        if m["direzione"]:
            dettaglio += f" {m['direzione']}"
        if m["raffica"] is not None:
            dettaglio += f" (raffica {m['raffica']:.0f})"
        voci.append(Voce("Vento", {"ok": "ok", "attenzione": "attenzione", "stop": "errore"}[livello],
                         dettaglio))

    if m["bottiglia"] is None:
        voci.append(Voce("Pressione bottiglia", "nd", "sensore non collegato"))
    elif m["bottiglia"] > meteo.BOTTIGLIA_MAX_BAR:
        voci.append(Voce("Pressione bottiglia", "errore",
                         f"{m['bottiglia']:.1f} bar: oltre {meteo.BOTTIGLIA_MAX_BAR:.0f} bar"))
    else:
        voci.append(Voce("Pressione bottiglia", "ok", f"{m['bottiglia']:.1f} bar"))

    if m["temperatura"] is None:
        voci.append(Voce("Meteo (BME280)", "nd", "sensore non collegato"))
    else:
        dettaglio = f"{m['temperatura']:.0f} °C  {m['umidita']:.0f}%"
        if m["pressione"]:
            dettaglio += f"  {m['pressione']:.0f} hPa"
        voci.append(Voce("Meteo (BME280)", "ok", dettaglio))

    return voci


def controlli_terra(valori_meteo, chiavetta_presente):
    """valori_meteo = None quando la centrale meteo e' disattivata."""
    voci = controlli_meteo(valori_meteo) if valori_meteo is not None else []
    voci.append(Voce("Chiavetta USB (CSV)", "ok", "inserita") if chiavetta_presente
                else Voce("Chiavetta USB (CSV)", "attenzione", "non inserita"))

    voci.append(Voce("Ora del sistema", "ok", "sincronizzata") if ora_sincronizzata()
                else Voce("Ora del sistema", "attenzione", "non sincronizzata: data CSV errata"))
    return voci


def riepilogo(voci, manuali_spuntati):
    """Ritorna (pronto, testo, livello) per la barra in fondo."""
    errori = sum(v.livello == "errore" for v in voci)
    avvisi = sum(v.livello == "attenzione" for v in voci)
    mancanti = manuali_spuntati.count(False)
    if errori:
        problemi = "1 problema" if errori == 1 else f"{errori} problemi"
        return False, f"NON PRONTO: {problemi} da risolvere", "errore"
    if mancanti:
        return False, f"Spunta i controlli manuali ({mancanti} mancanti)", "attenzione"
    if avvisi:
        return True, f"PRONTO AL LANCIO ({avvisi} avvisi da guardare)", "attenzione"
    return True, "PRONTO AL LANCIO", "ok"
