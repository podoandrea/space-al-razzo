"""
sorgente_demo.py
----------------
Sorgente dati finta che simula un lancio, per provare lo schermo sul PC
(o sul Raspberry senza razzo) con SPACEAL_INPUT_MODE=demo.

Si comporta come il firmware v1.6:
- costruisce pacchetti da 32 byte identici a quelli del razzo e li passa
  allo stesso decodificatore della radio vera (radio_v13.decodifica);
- rileva il lancio dalla spinta (oltre 3 g) e apre il paracadute
  all'apogeo, quando la quota scende 1 m sotto il massimo;
- "paracadute = 1" resta attivo fino alla fine del volo;
- nel campo stato: versione 16, MPU6050 e altimetro funzionanti;
- accetta i comandi della valigetta (B blocca, L libera l'ogiva): parte con
  l'ogiva libera e, se non la si blocca, la blocca da sola dopo 2 s.

Ciclo simulato di 25 s: 3 s in rampa, spinta, salita fino a ~40 m,
discesa sotto il paracadute. Ogni ciclo e' come riaccendere il razzo.
"""

import math
import random
import struct
import time

from radio_v13 import (CMD_APRI, CMD_CHIUDI, DIMENSIONE_PAYLOAD, FORMATO, STATO_APOGEO_ACC,
                       STATO_BMP_OK, STATO_LANCIO, STATO_MPU_OK, STATO_OGIVA_LIBERA,
                       STATO_V14, decodifica)


class SorgenteDemo:
    DURATA_CICLO = 25.0
    T_LANCIO = 3.0
    T_APOGEO = 7.0

    def __init__(self):
        self._inizio = time.monotonic()
        self._ciclo = -1

    def _riaccendi(self):
        self._lanciato = False
        self._t_lancio = 0.0
        self._massima = 0.0
        self._paracadute = False
        self._libera = True
        self._comandata = False

    def invia_comando(self, comando):
        if comando == CMD_APRI:
            self._libera, self._comandata = True, True
            if self._lanciato:
                self._paracadute = True
        elif comando == CMD_CHIUDI and not self._lanciato:
            self._libera, self._comandata = False, True
        return True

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

    def leggi_coordinate(self):
        time.sleep(0.1)  # come il razzo: un pacchetto ogni 100 ms
        trascorso = time.monotonic() - self._inizio
        ciclo, t = divmod(trascorso, self.DURATA_CICLO)
        if ciclo != self._ciclo:
            self._ciclo = ciclo
            self._riaccendi()

        pitch, roll, alt, amp = self._sensori(t)
        alt += random.uniform(-0.3, 0.3)  # rumore del barometro
        if t > 2 and not self._comandata:  # nessuno l'ha bloccata: lo fa la demo
            self._libera, self._comandata = False, True
        # Come il firmware v1.6: l'accelerometro vede l'apogeo poco prima dell'altimetro
        if not self._lanciato and amp > 30:
            self._lanciato, self._t_lancio = True, t
        if self._lanciato and not self._paracadute:
            self._massima = max(self._massima, alt)
            if t >= self.T_APOGEO:
                self._paracadute, self._libera = True, True

        stato = (STATO_V14 | (16 << 8) | STATO_MPU_OK | STATO_BMP_OK
                 | (STATO_LANCIO if self._lanciato else 0)
                 | (STATO_APOGEO_ACC if self._paracadute else 0)
                 | (STATO_OGIVA_LIBERA if self._libera else 0))
        valori = (int(pitch + random.uniform(-1, 1)), int(roll + random.uniform(-1, 1)),
                  int(max(0.0, alt) * 100), int(self._paracadute), amp, stato)
        dati = struct.pack(FORMATO, *valori)
        return decodifica(dati + bytes(DIMENSIONE_PAYLOAD - len(dati)))  # riempimento come RF24
