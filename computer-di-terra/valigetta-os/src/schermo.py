"""
schermo.py
----------
"Sistema operativo" della valigetta SPACE AL: un unico programma pygame
a schermo intero che parte all'accensione del Raspberry Pi, senza
desktop e senza browser.

Riusa la logica della dashboard in computer-di-terra/src (config,
stato del volo, pulsanti GPIO); la radio e' letta da radio_v13.py, che
segue il formato del firmware del razzo v1.3. La grafica e' disegnata
a mano pixel per pixel.

Prova sul PC (finestra 1024x600 con dati simulati):
    SPACEAL_INPUT_MODE=demo python src/schermo.py

Sul Raspberry Pi viene avviato dal servizio systemd (vedi sistema/).
Tasti: ESC = esci, F = schermo intero sì/no (solo per lo sviluppo).
"""

import math
import os
import random
import sys
import threading
import time
from datetime import datetime

# I moduli della stazione di terra vivono in computer-di-terra/src
QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, "..", "..", "computer-di-terra", "src"))

import pygame  # noqa: E402

import config  # noqa: E402
from gpio_compat import get_gpio  # noqa: E402
from state import FlightState, avvia_thread_cronometro  # noqa: E402

from chiavetta import copia_su_chiavetta  # noqa: E402
from lanci import Registro  # noqa: E402
from radio_v13 import RilevatoreCaduta  # noqa: E402

VERSIONE = "os-v0.3"

# Sorgente dati: "radio" (nRF24L01, firmware v1.3) oppure "demo" (lancio simulato)
MODALITA_INPUT = os.getenv("SPACEAL_INPUT_MODE", "radio")

# ---------------------------------------------------------------------
# Impostazioni dello schermo (sovrascrivibili con variabili d'ambiente)
# ---------------------------------------------------------------------
SCHERMO_INTERO = os.getenv("SPACEAL_SCHERMO_INTERO", "0") == "1"
RISOLUZIONE_FINESTRA = tuple(
    int(v) for v in os.getenv("SPACEAL_RISOLUZIONE", "1024x600").split("x")
)
FPS = int(os.getenv("SPACEAL_FPS", 25))
MOSTRA_CURSORE = os.getenv("SPACEAL_CURSORE", "0" if SCHERMO_INTERO else "1") == "1"
DURATA_SPLASH = float(os.getenv("SPACEAL_SPLASH_S", 2.0))
FILE_FONT = os.path.join(QUI, "..", "assets", "font.ttf")  # opzionale
FILE_LOGO = os.path.join(QUI, "..", "assets", "logo.png")  # logo senza sfondo
CARTELLA_LANCI = os.path.abspath(
    os.getenv("SPACEAL_CARTELLA_LANCI", os.path.join(QUI, "..", "lanci"))
)

# ---------------------------------------------------------------------
# Colori: cambia qui per ridisegnare tutto il tema
# ---------------------------------------------------------------------
SFONDO = (8, 10, 18)
PANNELLO = (20, 24, 38)
BORDO = (48, 56, 82)
TESTO = (232, 236, 246)
TESTO_DEBOLE = (128, 138, 164)
ACCENTO = (0, 190, 255)
BLU_LOGO = (0, 105, 255)  # il blu di "AL" nel logo
VERDE = (60, 220, 120)
GIALLO = (250, 200, 60)
ROSSO = (240, 70, 70)
CIELO = (40, 110, 190)
TERRA = (150, 95, 45)
COLORI_STORICO = [(150, 110, 240), (240, 140, 60), (90, 200, 200), (230, 90, 160)]


# ---------------------------------------------------------------------
# Telemetria: lettura dei dati in un thread separato, cosi' la grafica
# resta fluida anche se la radio si blocca
# ---------------------------------------------------------------------
class Telemetria:
    def __init__(self, stato: FlightState, registro: Registro):
        self.stato = stato
        self.registro = registro
        self._lock = threading.Lock()
        self.ultimo = {"x": 0.0, "y": 0.0, "alt": 0.0, "paracadute_aperto": False, "acc": 0.0}
        self.ultimo_ts = 0.0
        self.collegata = False
        self.errore = ""
        # Chi ha segnalato il paracadute: None, "razzo" o "terra"
        self.fonte_paracadute = None
        self._regola = RilevatoreCaduta()

    def avvia(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _crea_lettore(self):
        if MODALITA_INPUT == "demo":
            from sorgente_demo import SorgenteDemo
            return SorgenteDemo()
        if MODALITA_INPUT == "radio":
            from radio_v13 import RadioV13
            return RadioV13()
        raise ValueError(
            f"SPACEAL_INPUT_MODE non valida: '{MODALITA_INPUT}' (usa radio o demo)"
        )

    def _loop(self):
        while True:
            # Se la radio non c'e' o non risponde
            # riprova ogni 3 s invece di chiudere il programma.
            try:
                lettore = self._crea_lettore()
            except Exception as e:  # noqa: BLE001 - qualsiasi errore va mostrato a schermo
                self.collegata, self.errore = False, str(e)
                time.sleep(3)
                continue

            self.collegata, self.errore = True, ""
            while True:
                try:
                    dati = lettore.leggi_coordinate()
                except TimeoutError:
                    continue
                except Exception as e:  # noqa: BLE001
                    self.collegata, self.errore = False, str(e)
                    break
                if dati is None:
                    time.sleep(0.01)
                    continue
                self._nuovo_dato(dati)
            time.sleep(3)

    def _nuovo_dato(self, dati):
        with self._lock:
            self.ultimo = dati
            self.ultimo_ts = time.monotonic()
        if dati.get("paracadute_aperto"):
            self.fonte_paracadute = "razzo"
            self.stato.imposta_paracadute_aperto()
        # Stessa regola del firmware: se il pacchetto "paracadute = 1" va
        # perso, la caduta si vede comunque dall'accelerazione.
        if self._regola.aggiorna(dati.get("amp", 0)) and self.fonte_paracadute is None:
            self.fonte_paracadute = "terra"
            self.stato.imposta_paracadute_aperto()
        if self.stato.in_esecuzione:
            self.registro.aggiungi(self.stato.tempo, dati, self.stato.stato_paracadute)

    def reset(self):
        self.fonte_paracadute = None

    def leggi(self):
        with self._lock:
            return dict(self.ultimo), self.ultimo_ts


# ---------------------------------------------------------------------
# Elementi grafici
# ---------------------------------------------------------------------
class Font:
    """Cache dei font per dimensione (caricare un font e' lento)."""

    def __init__(self):
        self._cache = {}

    def __call__(self, dimensione):
        if dimensione not in self._cache:
            if os.path.exists(FILE_FONT):
                self._cache[dimensione] = pygame.font.Font(FILE_FONT, dimensione)
            else:
                self._cache[dimensione] = pygame.font.Font(None, dimensione)
        return self._cache[dimensione]


def scrivi(superficie, font, testo, colore, pos, ancora="topleft"):
    img = font.render(testo, True, colore)
    rett = img.get_rect(**{ancora: pos})
    superficie.blit(img, rett)
    return rett


class Pulsante:
    def __init__(self, testo, colore, azione):
        self.testo = testo
        self.colore = colore
        self.azione = azione
        self.rett = pygame.Rect(0, 0, 0, 0)
        self._premuto_fino = 0.0

    def premi(self):
        self._premuto_fino = time.monotonic() + 0.15
        self.azione()

    def disegna(self, sup, font):
        premuto = time.monotonic() < self._premuto_fino
        raggio = self.rett.height // 4
        if premuto:
            pygame.draw.rect(sup, self.colore, self.rett, border_radius=raggio)
            colore_testo = SFONDO
        else:
            pygame.draw.rect(sup, PANNELLO, self.rett, border_radius=raggio)
            pygame.draw.rect(sup, self.colore, self.rett, 3, border_radius=raggio)
            colore_testo = self.colore
        scrivi(sup, font, self.testo, colore_testo, self.rett.center, "center")


# ---------------------------------------------------------------------
# Applicazione
# ---------------------------------------------------------------------
class Schermo:
    def __init__(self):
        pygame.init()
        if SCHERMO_INTERO:
            self.sup = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.sup = pygame.display.set_mode(RISOLUZIONE_FINESTRA)
        pygame.display.set_caption("SPACE AL")
        pygame.mouse.set_visible(MOSTRA_CURSORE)
        self.font = Font()
        self.orologio = pygame.time.Clock()

        self.stato = FlightState()
        avvia_thread_cronometro(self.stato)
        self.registro = Registro(CARTELLA_LANCI)
        self.telemetria = Telemetria(self.stato, self.registro)
        self.telemetria.avvia()
        self.mostra_storico = True
        self.messaggio, self.colore_messaggio, self.messaggio_fino = "", TESTO, 0.0

        self.pulsanti = [
            Pulsante("AVVIA", VERDE, self.stato.avvia),
            Pulsante("PAUSA", GIALLO, self.stato.pausa),
            Pulsante("RESET", ROSSO, self._reset),
            Pulsante("STORICO", ACCENTO, self._inverti_storico),
            Pulsante("CSV", TESTO, self._esporta_csv),
        ]
        self._init_gpio()
        self._calcola_layout()

    # -------------------------------------------------------------- GPIO
    def _init_gpio(self):
        self.gpio = get_gpio()
        self.gpio.setmode(self.gpio.BCM)
        pud_up = getattr(self.gpio, "PUD_UP", None)
        # Pin fisico -> pulsante a schermo con la stessa funzione
        self.mappa_gpio = {
            config.PIN_AVVIA: self.pulsanti[0],
            config.PIN_PAUSA: self.pulsanti[1],
            config.PIN_RESET: self.pulsanti[2],
            config.PIN_REFRESH: self.pulsanti[3],
        }
        for pin in self.mappa_gpio:
            # Pull-up interno: senza, i pin 4 e 5 restano "flottanti" e
            # potrebbero leggere LOW a caso (= un RESET non voluto).
            if pud_up is not None:
                self.gpio.setup(pin, self.gpio.IN, pull_up_down=pud_up)
            else:
                self.gpio.setup(pin, self.gpio.IN)
        self.livelli_gpio = {pin: self.gpio.HIGH for pin in self.mappa_gpio}

    def _leggi_gpio(self):
        # Scatta solo sul fronte HIGH -> LOW: tenere premuto non ripete l'azione
        for pin, pulsante in self.mappa_gpio.items():
            livello = self.gpio.input(pin)
            if livello == self.gpio.LOW and self.livelli_gpio[pin] != self.gpio.LOW:
                pulsante.premi()
            self.livelli_gpio[pin] = livello

    def _reset(self):
        self.registro.archivia()
        self.stato.reset()
        self.telemetria.reset()

    def _mostra_messaggio(self, testo, colore=TESTO, secondi=5):
        self.messaggio, self.colore_messaggio = testo, colore
        self.messaggio_fino = time.monotonic() + secondi

    def _esporta_csv(self):
        # In un thread: montare la chiavetta puo' richiedere qualche secondo
        self._mostra_messaggio("Salvataggio CSV...", GIALLO, 30)
        threading.Thread(target=self._salva_csv, daemon=True).start()

    def _salva_csv(self):
        try:
            os.makedirs(CARTELLA_LANCI, exist_ok=True)
            nome = datetime.now().strftime("lanci_%Y-%m-%d_%H-%M.csv")
            file = os.path.join(CARTELLA_LANCI, nome)
            n = self.registro.esporta_csv(file)
            if n == 0:
                self._mostra_messaggio("Nessun lancio da salvare", GIALLO)
                return
            try:
                su_chiavetta = copia_su_chiavetta(file)
            except Exception as e:  # noqa: BLE001
                print(f"Errore chiavetta: {e}")
                self._mostra_messaggio("Errore chiavetta: CSV salvato solo sul Pi", ROSSO)
                return
            lanci = "1 lancio salvato" if n == 1 else f"{n} lanci salvati"
            if su_chiavetta:
                self._mostra_messaggio(f"{lanci} su chiavetta: {nome}", VERDE)
            else:
                self._mostra_messaggio(f"Nessuna chiavetta: {lanci} in lanci/", GIALLO)
        except OSError as e:
            print(f"Errore CSV: {e}")
            self._mostra_messaggio("Errore nel salvataggio del CSV", ROSSO)

    def _inverti_storico(self):
        self.mostra_storico = not self.mostra_storico

    # ------------------------------------------------------------ layout
    def _calcola_layout(self):
        """Tutte le misure sono in proporzione allo schermo: funziona a
        1024x600, 1280x800 o qualsiasi altra risoluzione."""
        W, H = self.sup.get_size()
        self.W, self.H = W, H
        m = max(8, H // 40)
        self.m = m
        h_barra = H // 10
        h_pulsanti = H // 6

        self.r_barra = pygame.Rect(0, 0, W, h_barra)
        y_corpo = h_barra + m
        h_corpo = H - h_barra - h_pulsanti - 3 * m
        larg_grafico = int(W * 0.62)
        h_alt = (h_corpo - m) * 55 // 100
        self.r_alt = pygame.Rect(m, y_corpo, larg_grafico - m, h_alt)
        self.r_acc = pygame.Rect(
            m, y_corpo + h_alt + m, larg_grafico - m, h_corpo - h_alt - m
        )
        self.r_lato = pygame.Rect(
            larg_grafico + m, y_corpo, W - larg_grafico - 2 * m, h_corpo
        )

        y_p = H - h_pulsanti - m
        n = len(self.pulsanti)
        larg_p = (W - (n + 1) * m) // n
        for i, p in enumerate(self.pulsanti):
            p.rett = pygame.Rect(m + i * (larg_p + m), y_p, larg_p, h_pulsanti)

        # Dimensioni dei testi
        self.f_titolo = self.font(int(h_barra * 0.7))
        self.f_grande = self.font(int(H * 0.12))
        self.f_medio = self.font(int(H * 0.055))
        self.f_piccolo = self.font(int(H * 0.04))
        self.f_pulsante = self.font(int(h_pulsanti * 0.4))

        self.sfondo = self._disegna_sfondo()
        self._prepara_orizzonte()

    def _disegna_sfondo(self):
        """Parti fisse disegnate una volta sola: risparmia CPU sul Pi 2."""
        sfondo = pygame.Surface((self.W, self.H))
        sfondo.fill(SFONDO)
        rnd = random.Random(42)
        for _ in range(self.W * self.H // 2500):
            x, y = rnd.randrange(self.W), rnd.randrange(self.H)
            luce = rnd.randint(60, 200)
            sfondo.set_at((x, y), (luce, luce, min(255, luce + 30)))
        raggio = self.m
        for r in (self.r_alt, self.r_acc, self.r_lato):
            pygame.draw.rect(sfondo, PANNELLO, r, border_radius=raggio)
            pygame.draw.rect(sfondo, BORDO, r, 2, border_radius=raggio)
        pygame.draw.line(
            sfondo, BORDO, self.r_barra.bottomleft, self.r_barra.bottomright, 2
        )
        return sfondo

    def _prepara_orizzonte(self):
        # Indicatore di assetto: maschera circolare preparata una volta
        self.d_orizz = int(min(self.r_lato.width * 0.55, self.r_lato.height * 0.32))
        d = self.d_orizz
        self.maschera_orizz = pygame.Surface((d, d), pygame.SRCALPHA)
        self.maschera_orizz.fill(PANNELLO + (255,))
        pygame.draw.circle(self.maschera_orizz, (0, 0, 0, 0), (d // 2, d // 2), d // 2)
        self.sup_orizz = pygame.Surface((d, d))

    # ------------------------------------------------------------ disegno
    def _disegna_barra(self, dati, ts):
        m = self.m
        scrivi(self.sup, self.f_titolo, "SPACE AL", TESTO,
               (m * 2, self.r_barra.centery), "midleft")

        # Stato della sorgente dati
        tel = self.telemetria
        modo = MODALITA_INPUT.upper()
        if not tel.collegata:
            colore, testo = ROSSO, f"{modo}: NON COLLEGATA"
        elif time.monotonic() - ts < 2:
            colore, testo = VERDE, f"{modo}: DATI OK"
        else:
            colore, testo = GIALLO, f"{modo}: IN ATTESA"
        x = self.W - m * 2
        r = scrivi(self.sup, self.f_piccolo, testo, colore,
                   (x, self.r_barra.centery), "midright")
        pygame.draw.circle(self.sup, colore,
                           (r.left - m, self.r_barra.centery), m // 2 + 2)
        if time.monotonic() < self.messaggio_fino:
            scrivi(self.sup, self.f_piccolo, self.messaggio, self.colore_messaggio,
                   (self.W // 2, self.r_barra.centery), "center")
        else:
            scrivi(self.sup, self.f_piccolo, VERSIONE, TESTO_DEBOLE,
                   (self.W // 2, self.r_barra.centery), "center")

    def _disegna_grafici(self):
        archiviati, corrente = self.registro.snapshot()
        lanci = []  # (numero, lancio, colore, spessore)
        if self.mostra_storico:
            ultimi = archiviati[-len(COLORI_STORICO):]
            primo = len(archiviati) - len(ultimi) + 1
            for i, lancio in enumerate(ultimi):
                lanci.append((primo + i, lancio, COLORI_STORICO[i], 2))
        if corrente:
            lanci.append((len(archiviati) + 1, corrente, ACCENTO, 3))

        t_max = max([10.0] + [lancio.durata() for _, lancio, _, _ in lanci])
        self._disegna_grafico(self.r_alt, "Altitudine (m)", lanci, 1, t_max, 10.0)
        self._disegna_grafico(self.r_acc, "Accelerazione (g)", lanci, 2, t_max, 3.0,
                              segna_paracadute=True)

        # Legenda dei lanci visibili
        r = self.r_alt.inflate(-self.m * 2, -self.m * 2)
        x = r.right
        for numero, _, colore, spessore in reversed(lanci):
            testo = "in corso" if spessore == 3 else f"L{numero}"
            rt = scrivi(self.sup, self.f_piccolo, testo, colore, (x, r.top), "topright")
            x = rt.left - self.m

    def _disegna_grafico(self, rett, titolo, lanci, colonna, t_max, minimo,
                         segna_paracadute=False):
        """Un grafico nel tempo; colonna = indice del valore nei campioni
        (1 = altitudine, 2 = accelerazione)."""
        r = rett.inflate(-self.m * 2, -self.m * 2)
        rt = scrivi(self.sup, self.f_piccolo, titolo, TESTO, r.topleft)
        area = pygame.Rect(r.left + self.m * 4, rt.bottom + self.m,
                           r.width - self.m * 4, r.bottom - rt.bottom - self.m * 3)

        v_max = minimo
        for _, lancio, _, _ in lanci:
            if lancio.campioni:
                v_max = max(v_max, max(c[colonna] for c in lancio.campioni))
        v_max *= 1.1

        n_righe = 4 if area.height > self.H // 5 else 2
        decimali = 0 if v_max >= 20 else 1
        for i in range(n_righe + 1):  # griglia orizzontale
            y = area.bottom - area.height * i / n_righe
            pygame.draw.line(self.sup, BORDO, (area.left, y), (area.right, y), 1)
            scrivi(self.sup, self.f_piccolo, f"{v_max * i / n_righe:.{decimali}f}",
                   TESTO_DEBOLE, (area.left - self.m, y), "midright")
        scrivi(self.sup, self.f_piccolo, f"{t_max:.0f} s", TESTO_DEBOLE,
               (area.right, area.bottom + 2), "topright")

        def punto(t, v):
            return (area.left + area.width * t / t_max,
                    area.bottom - area.height * v / v_max)

        self.sup.set_clip(area.inflate(4, 4))  # la linea non esce dal riquadro
        for _, lancio, colore, spessore in lanci:
            campioni = lancio.campioni
            if len(campioni) < 2:
                continue
            passo = max(1, len(campioni) // area.width)  # max 1 punto per pixel
            punti = [punto(c[0], c[colonna]) for c in campioni[::passo]]
            pygame.draw.lines(self.sup, colore, False, punti, spessore)
        self.sup.set_clip(None)

        if not segna_paracadute:
            return
        # Punto dove si e' aperto il paracadute, per ogni lancio visibile
        for _, lancio, colore, spessore in lanci:
            if lancio.t_paracadute is None:
                continue
            vicino = min(lancio.campioni, key=lambda c: abs(c[0] - lancio.t_paracadute))
            p = punto(lancio.t_paracadute, vicino[colonna])
            raggio = self.m // 2 + 3 if spessore == 3 else self.m // 2
            pygame.draw.circle(self.sup, VERDE, p, raggio)
            pygame.draw.circle(self.sup, TESTO, p, raggio, 2)
            if spessore == 3:  # etichetta solo sul lancio in corso
                scrivi(self.sup, self.f_piccolo, "paracadute", VERDE,
                       (p[0] + raggio + 4, p[1] - raggio), "bottomleft")

    def _disegna_lato(self, dati):
        r = self.r_lato.inflate(-self.m * 2, -self.m * 2)
        cx = r.centerx

        # Cronometro
        scrivi(self.sup, self.f_piccolo, "CRONOMETRO", TESTO_DEBOLE, (cx, r.top), "midtop")
        colore = VERDE if self.stato.in_esecuzione else TESTO
        rt = scrivi(self.sup, self.f_grande, f"{self.stato.tempo:5.1f} s", colore,
                    (cx, r.top + self.m * 3), "midtop")

        # Altitudine attuale
        ra = scrivi(self.sup, self.f_medio,
                    f"ALT {dati['alt']:.1f} m   ACC {dati.get('acc', 0):.1f} g",
                    ACCENTO, (cx, rt.bottom + self.m), "midtop")

        # Indicatore di assetto (orizzonte artificiale)
        self._disegna_orizzonte(dati["y"], dati["x"], (cx, ra.bottom + self.m + self.d_orizz // 2))
        y_testo = ra.bottom + self.m * 2 + self.d_orizz
        scrivi(self.sup, self.f_piccolo, f"PITCH {dati['y']:+.0f}°   ROLL {dati['x']:+.0f}°",
               TESTO, (cx, y_testo), "midtop")

        # Paracadute
        aperto = self.stato.stato_paracadute
        colore = VERDE if aperto else ROSSO
        testo = "PARACADUTE APERTO" if aperto else "PARACADUTE CHIUSO"
        if aperto and self.telemetria.fonte_paracadute == "terra":
            testo = "APERTO (rilevato da terra)"
        rp = pygame.Rect(0, 0, r.width, self.H // 12)
        rp.midbottom = r.midbottom
        pygame.draw.rect(self.sup, colore, rp, 3, border_radius=rp.height // 2)
        if aperto:  # lampeggia piano quando e' aperto
            luce = int(60 + 40 * math.sin(time.monotonic() * 4))
            pygame.draw.rect(self.sup, (0, luce, 0), rp.inflate(-6, -6),
                             border_radius=rp.height // 2)
        scrivi(self.sup, self.f_piccolo, testo, colore, rp.center, "center")

    def _disegna_orizzonte(self, pitch, roll, centro):
        d = self.d_orizz
        s = self.sup_orizz
        s.fill(CIELO)
        a = math.radians(roll)
        direzione = (math.cos(a), math.sin(a))
        normale = (-math.sin(a), math.cos(a))  # verso la terra
        spost = max(-60, min(60, pitch)) * (d / 2) / 60
        c = (d / 2 + normale[0] * spost, d / 2 + normale[1] * spost)
        p1 = (c[0] + direzione[0] * d, c[1] + direzione[1] * d)
        p2 = (c[0] - direzione[0] * d, c[1] - direzione[1] * d)
        p3 = (p2[0] + normale[0] * d * 2, p2[1] + normale[1] * d * 2)
        p4 = (p1[0] + normale[0] * d * 2, p1[1] + normale[1] * d * 2)
        pygame.draw.polygon(s, TERRA, [p1, p2, p3, p4])
        pygame.draw.line(s, TESTO, p1, p2, 2)
        # Simbolo fisso del razzo al centro
        pygame.draw.line(s, GIALLO, (d * 0.3, d / 2), (d * 0.7, d / 2), 4)
        pygame.draw.circle(s, GIALLO, (d // 2, d // 2), 4)
        s.blit(self.maschera_orizz, (0, 0))
        rett = s.get_rect(center=centro)
        self.sup.blit(s, rett)
        pygame.draw.circle(self.sup, BORDO, centro, d // 2, 3)

    def _carica_logo(self, larghezza):
        """Logo SPACE AL (PNG trasparente) ridimensionato una volta sola."""
        try:
            logo = pygame.image.load(FILE_LOGO).convert_alpha()
        except (pygame.error, FileNotFoundError):
            return None
        altezza = round(logo.get_height() * larghezza / logo.get_width())
        return pygame.transform.smoothscale(logo, (larghezza, altezza))

    def _splash(self):
        """Schermata di avvio con il logo, come all'accensione di un OS."""
        fondo = pygame.Surface((self.W, self.H))
        fondo.fill(SFONDO)
        rnd = random.Random(7)
        for _ in range(self.W * self.H // 2500):
            luce = rnd.randint(60, 200)
            fondo.set_at((rnd.randrange(self.W), rnd.randrange(self.H)),
                         (luce, luce, min(255, luce + 30)))

        logo = self._carica_logo(int(self.W * 0.5))
        if logo is None:  # senza assets/logo.png resta la scritta
            logo = self.font(self.H // 5).render("SPACE AL", True, TESTO)
        r_logo = logo.get_rect(center=(self.W // 2, self.H * 45 // 100))
        barra_piena = pygame.Rect(0, 0, self.W // 4, 4)
        barra_piena.midtop = (self.W // 2, r_logo.bottom + self.H // 12)

        inizio = time.monotonic()
        while time.monotonic() - inizio < DURATA_SPLASH:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    return False
            avanzamento = (time.monotonic() - inizio) / DURATA_SPLASH
            self.sup.blit(fondo, (0, 0))

            # Il logo compare in dissolvenza e sale leggermente
            comparsa = min(1.0, avanzamento * 2.5)
            logo.set_alpha(int(255 * comparsa))
            spost = int((1 - comparsa) ** 2 * self.H * 0.03)
            self.sup.blit(logo, r_logo.move(0, spost))

            pygame.draw.rect(self.sup, BORDO, barra_piena, border_radius=2)
            barra = barra_piena.copy()
            barra.width = int(barra.width * avanzamento)
            pygame.draw.rect(self.sup, BLU_LOGO, barra, border_radius=2)
            scrivi(self.sup, self.f_piccolo, VERSIONE, TESTO_DEBOLE,
                   (self.W // 2, self.H - self.m * 2), "midbottom")
            pygame.display.flip()
            self.orologio.tick(FPS)
        logo.set_alpha(None)
        return True

    # ------------------------------------------------------------ ciclo
    def esegui(self):
        if not self._splash():
            return
        while True:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    return
                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_ESCAPE:
                        return
                    if evento.key == pygame.K_f:
                        pygame.display.toggle_fullscreen()
                # Il touchscreen arriva come click del mouse
                if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                    for p in self.pulsanti:
                        if p.rett.collidepoint(evento.pos):
                            p.premi()

            self._leggi_gpio()
            dati, ts = self.telemetria.leggi()

            self.sup.blit(self.sfondo, (0, 0))
            self._disegna_barra(dati, ts)
            self._disegna_grafici()
            self._disegna_lato(dati)
            for p in self.pulsanti:
                p.disegna(self.sup, self.f_pulsante)
            pygame.display.flip()
            self.orologio.tick(FPS)

    def chiudi(self):
        self.gpio.cleanup()
        pygame.quit()


if __name__ == "__main__":
    schermo = Schermo()
    try:
        schermo.esegui()
    finally:
        schermo.chiudi()
