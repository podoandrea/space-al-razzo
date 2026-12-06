"""
sorgente_demo.py
----------------
Sorgente dati finta che simula un lancio, per provare lo schermo sul PC
(o sul Raspberry senza razzo) con SPACEAL_INPUT_MODE=demo.

Si comporta come il firmware v1.3:
- costruisce pacchetti da 32 byte identici a quelli del razzo e li passa
  allo stesso decodificatore della radio vera (radio_v13.decodifica);
- decide quando aprire il paracadute con la stessa regola del firmware
  (radio_v13.RilevatoreCaduta) applicata all'accelerazione simulata;
- manda "paracadute = 1" in UN SOLO pacchetto, poi resta muto per 1,5 s
  (delay(500) + delay(1000) nel firmware) e torna a "paracadute = 0".

Con SPACEAL_DEMO_PERDI_PARACADUTE=1 il pacchetto "paracadute = 1" va
perso, come puo' succedere in volo: serve a provare che la stazione di
terra se ne accorge lo stesso.

Ciclo simulato di 25 s: 3 s in rampa, spinta, salita fino a ~40 m,
discesa sotto il paracadute.
"""

import math
import os
import random
import struct
import time

from radio_v13 import DIMENSIONE_PAYLOAD, FORMATO, RilevatoreCaduta, decodifica

PERDI_PARACADUTE = os.getenv("SPACEAL_DEMO_PERDI_PARACADUTE", "0") == "1"


class SorgenteDemo:
    DURATA_CICLO = 25.0
    T_LANCIO = 3.0
    T_APOGEO = 7.0

    def __init__(self):
        self._inizio = time.monotonic()
        self._regola = RilevatoreCaduta()
        self._ultimo_t = 0.0
        self._coda = []  # pacchetti gia' pronti da mandare subito
        self._muto_fino = 0.0  # il razzo e' fermo nei delay() e non trasmette

    def _sensori(self, t):
        """Valori "veri" del volo simulato: pitch, roll, altitudine (m), Amp (g*10)."""
        if t < self.T_LANCIO:  # in rampa: l'accelerometro legge 1 g
            return 0.0, 0.0, 0.0, 10 + random.randint(-1, 1)
        s = t - self.T_LANCIO
        if t < self.T_APOGEO:
            alt = 40 * math.sin(s / (self.T_APOGEO - self.T_LANCIO) * math.pi / 2)
        else:
            alt = max(0.0, 40 - (t - self.T_APOGEO) * 2.3)
        if s < 0.4:  # spinta dell'acqua
            amp = 35 + random.randint(-3, 3)
        elif t < self.T_APOGEO:  # volo libero: l'accelerometro legge quasi 0 g
            amp = 2 + random.randint(-1, 1)
        else:  # appeso al paracadute: di nuovo circa 1 g
            amp = 10 + random.randint(-1, 1)
        pitch = (8 if t < self.T_APOGEO else 25) * math.sin(t * 1.7)
        roll = (5 if t < self.T_APOGEO else 20) * math.sin(t * 1.1)
        return pitch, roll, alt, amp

    def _pacchetto(self, pitch, roll, alt, para, amp):
        valori = (
            int(pitch + random.uniform(-1, 1)),
            int(roll + random.uniform(-1, 1)),
            int(max(0.0, alt + random.uniform(-0.3, 0.3)) * 100),  # cm
            para,
            amp,
        )
        dati = struct.pack(FORMATO, *valori)
        return dati + bytes(DIMENSIONE_PAYLOAD - len(dati))  # riempimento come RF24

    def leggi_coordinate(self):
        time.sleep(0.1)  # come il razzo: un pacchetto ogni ~100 ms
        if self._coda:
            return decodifica(self._coda.pop(0))
        if time.monotonic() < self._muto_fino:
            return None

        t = (time.monotonic() - self._inizio) % self.DURATA_CICLO
        if t < self._ultimo_t:  # nuovo ciclo: come riaccendere il razzo
            self._regola = RilevatoreCaduta()
        self._ultimo_t = t

        pitch, roll, alt, amp = self._sensori(t)
        if self._regola.aggiorna(amp):  # "cado!!" (righe 112-118)
            if not PERDI_PARACADUTE:
                self._coda.append(self._pacchetto(pitch, roll, alt, 1, amp))
            self._muto_fino = time.monotonic() + 1.5  # delay(500) + delay(1000)
        # radio.write della riga 99: parte prima del controllo del paracadute
        return decodifica(self._pacchetto(pitch, roll, alt, 0, amp))
