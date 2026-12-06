"""
lanci.py
--------
Registro dei lanci: tiene i dati del lancio in corso e di quelli finiti,
li salva su disco e li esporta in CSV.

- Il lancio in corso si registra mentre il cronometro e' avviato.
- Al RESET il lancio viene archiviato e aggiunto a lanci/lanci.jsonl
  (una riga per lancio), cosi' resta anche dopo lo spegnimento.
- Il CSV contiene tutti i lanci, ognuno con giorno, ora e minuti di
  inizio. Data e ora compaiono solo nel CSV, non sullo schermo.

Separatore ";" e virgola decimale: il file si apre bene con Excel in
italiano.
"""

import csv
import json
import os
import threading
from datetime import datetime

FORMATO_DATA = "%Y-%m-%d %H:%M"


class Lancio:
    def __init__(self, inizio, campioni=None, t_paracadute=None):
        self.inizio = inizio  # datetime del primo campione
        # Campioni: (tempo s, altitudine m, accelerazione g, pitch, roll)
        self.campioni = campioni if campioni is not None else []
        self.t_paracadute = t_paracadute  # secondi dal via, None = non aperto

    def copia(self):
        return Lancio(self.inizio, list(self.campioni), self.t_paracadute)

    def durata(self):
        return self.campioni[-1][0] if self.campioni else 0.0

    def come_dict(self):
        return {
            "inizio": self.inizio.strftime(FORMATO_DATA),
            "campioni": self.campioni,
            "t_paracadute": self.t_paracadute,
        }

    @staticmethod
    def da_dict(d):
        return Lancio(
            datetime.strptime(d["inizio"], FORMATO_DATA),
            [tuple(c) for c in d["campioni"]],
            d.get("t_paracadute"),
        )


class Registro:
    def __init__(self, cartella):
        self.cartella = cartella
        self.file_storico = os.path.join(cartella, "lanci.jsonl")
        self._lock = threading.Lock()
        self.archiviati = self._carica()
        self.corrente = None

    def _carica(self):
        lanci = []
        if not os.path.exists(self.file_storico):
            return lanci
        with open(self.file_storico, encoding="utf-8") as f:
            for riga in f:
                try:
                    lanci.append(Lancio.da_dict(json.loads(riga)))
                except (ValueError, KeyError):
                    pass  # riga rovinata (es. corrente staccata mentre scriveva)
        return lanci

    def aggiungi(self, t, dati, paracadute_aperto):
        """Chiamata dal thread della radio per ogni pacchetto, a cronometro avviato."""
        with self._lock:
            if self.corrente is None:
                self.corrente = Lancio(datetime.now())
            self.corrente.campioni.append((
                round(t, 2), dati["alt"], dati.get("acc", 0.0), dati["y"], dati["x"],
            ))
            if paracadute_aperto and self.corrente.t_paracadute is None:
                self.corrente.t_paracadute = round(t, 2)

    def archivia(self):
        """RESET: il lancio in corso passa nello storico e viene salvato su disco."""
        with self._lock:
            lancio, self.corrente = self.corrente, None
            if lancio is None or not lancio.campioni:
                return
            self.archiviati.append(lancio)
        os.makedirs(self.cartella, exist_ok=True)
        with open(self.file_storico, "a", encoding="utf-8") as f:
            f.write(json.dumps(lancio.come_dict()) + "\n")

    def snapshot(self):
        with self._lock:
            corrente = self.corrente.copia() if self.corrente else None
            return list(self.archiviati), corrente

    def esporta_csv(self, percorso):
        """Scrive tutti i lanci (anche quello in corso). Ritorna quanti sono."""
        archiviati, corrente = self.snapshot()
        lanci = archiviati + ([corrente] if corrente and corrente.campioni else [])

        def num(v):
            return f"{v:.2f}".replace(".", ",")

        with open(percorso, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow([
                "Lancio", "Data e ora", "Tempo (s)", "Altitudine (m)",
                "Accelerazione (g)", "Pitch (gradi)", "Roll (gradi)", "Paracadute",
            ])
            for n, lancio in enumerate(lanci, start=1):
                data = lancio.inizio.strftime(FORMATO_DATA)
                for t, alt, acc, pitch, roll in lancio.campioni:
                    aperto = lancio.t_paracadute is not None and t >= lancio.t_paracadute
                    w.writerow([
                        n, data, num(t), num(alt), num(acc),
                        f"{pitch:.0f}", f"{roll:.0f}", "APERTO" if aperto else "CHIUSO",
                    ])
        return len(lanci)
