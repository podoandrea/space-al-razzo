"""
meteo.py
--------
Mini centrale meteo della valigetta: le condizioni che contano per un
lancio di razzi ad acqua.

Sensori (tutti facoltativi: quello che manca compare come "N/D"):

- BME280 (I2C, indirizzo 0x76 o 0x77): temperatura, umidita', pressione
  dell'aria. Pin fisici 3 (SDA) e 5 (SCL), alimentazione 3,3 V.
- Anemometro a coppette con contatto reed (es. kit SparkFun SEN-15901 /
  Misol WH-SP-WD): un impulso al secondo = 2,4 km/h. Tra il GPIO16
  (pin fisico 36) e GND. Si attiva con SPACEAL_ANEMOMETRO=1.
- ADS1115 (convertitore analogico, I2C 0x48), alimentato a 3,3 V:
  - A0: sensore di pressione della bottiglia 0,5-4,5 V, attraverso un
    partitore 10 kOhm / 20 kOhm (4,5 V -> 3,0 V);
  - A1: banderuola del kit vento, con resistenza da 10 kOhm verso 3,3 V.

I driver usano solo /dev/i2c-1 e la libreria standard: non serve
installare niente (il Raspberry puo' anche essere senza internet).
"""

import math
import os
import random
import struct
import sys
import threading
import time
from collections import deque

# ---------------------------------------------------------------------
# Impostazioni
# ---------------------------------------------------------------------
BUS_I2C = int(os.getenv("SPACEAL_I2C_BUS", 1))
PIN_ANEMOMETRO = int(os.getenv("SPACEAL_PIN_ANEMOMETRO", 16))  # pin fisico 36
ANEMOMETRO_ATTIVO = os.getenv("SPACEAL_ANEMOMETRO", "0") == "1"
KMH_PER_IMPULSO_AL_SECONDO = 2.4  # kit SparkFun / Misol
FONDOSCALA_BOTTIGLIA_BAR = float(os.getenv("SPACEAL_BOTTIGLIA_FONDOSCALA_BAR", 12))
PARTITORE_BOTTIGLIA = float(os.getenv("SPACEAL_BOTTIGLIA_PARTITORE", 2 / 3))

# Soglie (indicative: decidi tu le tue regole di sicurezza)
VENTO_ATTENZIONE_KMH = float(os.getenv("SPACEAL_VENTO_ATTENZIONE", 15))
VENTO_STOP_KMH = float(os.getenv("SPACEAL_VENTO_STOP", 25))
BOTTIGLIA_MAX_BAR = float(os.getenv("SPACEAL_BOTTIGLIA_MAX_BAR", 7))

DIREZIONI = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
             "S", "SSO", "SO", "OSO", "O", "ONO", "NO", "NNO"]
# Resistenza della banderuola per ogni direzione (datasheet SparkFun SEN-15901)
RESISTENZE_BANDERUOLA = [33000, 6570, 8200, 891, 1000, 688, 2200, 1410,
                         3900, 3140, 16000, 14120, 120000, 42120, 64900, 21880]


# ---------------------------------------------------------------------
# I2C senza librerie esterne
# ---------------------------------------------------------------------
class I2C:
    I2C_SLAVE = 0x0703

    def __init__(self, indirizzo, bus=BUS_I2C):
        import fcntl
        self.fd = os.open(f"/dev/i2c-{bus}", os.O_RDWR)
        fcntl.ioctl(self.fd, self.I2C_SLAVE, indirizzo)

    def scrivi(self, registro, *valori):
        os.write(self.fd, bytes([registro, *valori]))

    def leggi(self, registro, n):
        os.write(self.fd, bytes([registro]))
        return os.read(self.fd, n)


class BME280:
    def __init__(self):
        for indirizzo in (0x76, 0x77):
            try:
                self.i2c = I2C(indirizzo)
                chip = self.i2c.leggi(0xD0, 1)[0]
            except OSError:
                continue
            if chip == 0x60:
                break
        else:
            raise OSError("BME280 non trovato")
        c = self.i2c.leggi(0x88, 26)
        (self.T1, self.T2, self.T3, self.P1, self.P2, self.P3, self.P4, self.P5,
         self.P6, self.P7, self.P8, self.P9) = struct.unpack("<HhhHhhhhhhhh", c[:24])
        self.H1 = c[25]
        h = self.i2c.leggi(0xE1, 7)
        self.H2 = struct.unpack("<h", h[0:2])[0]
        self.H3 = h[2]
        h4 = (h[3] << 4) | (h[4] & 0x0F)
        h5 = (h[5] << 4) | (h[4] >> 4)
        self.H4 = h4 - 4096 if h4 > 2047 else h4
        self.H5 = h5 - 4096 if h5 > 2047 else h5
        self.H6 = struct.unpack("<b", h[6:7])[0]
        self.i2c.scrivi(0xF2, 0x01)  # umidita' x1
        self.i2c.scrivi(0xF4, 0x27)  # temperatura x1, pressione x1, modo normale
        self.i2c.scrivi(0xF5, 0xA0)  # una misura al secondo
        time.sleep(0.05)

    def leggi(self):
        """Ritorna (temperatura C, umidita' %, pressione hPa).
        Formule del datasheet Bosch, versione in virgola mobile."""
        d = self.i2c.leggi(0xF7, 8)
        adc_p = (d[0] << 12) | (d[1] << 4) | (d[2] >> 4)
        adc_t = (d[3] << 12) | (d[4] << 4) | (d[5] >> 4)
        adc_h = (d[6] << 8) | d[7]

        v1 = (adc_t / 16384.0 - self.T1 / 1024.0) * self.T2
        v2 = ((adc_t / 131072.0 - self.T1 / 8192.0) ** 2) * self.T3
        t_fine = v1 + v2
        temperatura = t_fine / 5120.0

        v1 = t_fine / 2.0 - 64000.0
        v2 = v1 * v1 * self.P6 / 32768.0
        v2 = v2 + v1 * self.P5 * 2.0
        v2 = v2 / 4.0 + self.P4 * 65536.0
        v1 = (self.P3 * v1 * v1 / 524288.0 + self.P2 * v1) / 524288.0
        v1 = (1.0 + v1 / 32768.0) * self.P1
        pressione = None
        if v1:
            p = 1048576.0 - adc_p
            p = (p - v2 / 4096.0) * 6250.0 / v1
            v1 = self.P9 * p * p / 2147483648.0
            v2 = p * self.P8 / 32768.0
            pressione = (p + (v1 + v2 + self.P7) / 16.0) / 100.0

        h = t_fine - 76800.0
        h = (adc_h - (self.H4 * 64.0 + self.H5 / 16384.0 * h)) * (
            self.H2 / 65536.0 * (1.0 + self.H6 / 67108864.0 * h
                                 * (1.0 + self.H3 / 67108864.0 * h)))
        h = h * (1.0 - self.H1 * h / 524288.0)
        umidita = max(0.0, min(100.0, h))
        return temperatura, umidita, pressione


class ADS1115:
    def __init__(self, indirizzo=0x48):
        self.i2c = I2C(indirizzo)
        self.i2c.leggi(0x01, 2)  # solleva OSError se non risponde

    def volt(self, canale):
        # Singola misura, canale contro GND, fondo scala +-4,096 V, 128 misure/s
        config = 0x8000 | ((4 + canale) << 12) | (1 << 9) | (1 << 8) | (4 << 5) | 3
        self.i2c.scrivi(0x01, config >> 8, config & 0xFF)
        time.sleep(0.01)
        grezzo = struct.unpack(">h", self.i2c.leggi(0x00, 2))[0]
        return grezzo * 4.096 / 32768


def direzione_da_tensione(v, alimentazione=3.3, pullup=10000):
    """Direzione della banderuola dalla tensione del partitore; None se scollegata."""
    if v is None or v > alimentazione - 0.08:
        return None
    attese = [alimentazione * r / (r + pullup) for r in RESISTENZE_BANDERUOLA]
    i = min(range(16), key=lambda k: abs(attese[k] - v))
    return DIREZIONI[i]


def bar_da_tensione(v_adc):
    """Pressione della bottiglia (bar relativi) dalla tensione letta; None se scollegato."""
    if v_adc is None:
        return None
    v = v_adc / PARTITORE_BOTTIGLIA
    if v < 0.3:  # sotto 0,5 V di parecchio: sensore non collegato
        return None
    return max(0.0, (v - 0.5) / 4.0 * FONDOSCALA_BOTTIGLIA_BAR)


# ---------------------------------------------------------------------
# Centrale meteo: legge i sensori in un thread, una volta al secondo
# ---------------------------------------------------------------------
class Meteo:
    def __init__(self, gpio=None, demo=False):
        self.demo = demo
        self._lock = threading.Lock()
        self._impulsi = deque()  # istanti degli impulsi dell'anemometro
        self.valori = {
            "temperatura": None, "umidita": None, "pressione": None,
            "vento": None, "raffica": None, "direzione": None, "bottiglia": None,
        }
        self.bme = self.ads = None
        if not demo:
            self._apri_sensori(gpio)

    def _apri_sensori(self, gpio):
        if not sys.platform.startswith("linux"):
            return
        try:
            self.bme = BME280()
        except OSError as e:
            print(f"Meteo: {e}")
        try:
            self.ads = ADS1115()
        except OSError:
            print("Meteo: ADS1115 non trovato (bottiglia e banderuola N/D)")
        if ANEMOMETRO_ATTIVO and hasattr(gpio, "add_event_detect"):
            gpio.setup(PIN_ANEMOMETRO, gpio.IN, pull_up_down=gpio.PUD_UP)
            gpio.add_event_detect(PIN_ANEMOMETRO, gpio.FALLING,
                                  callback=self._impulso, bouncetime=5)

    def _impulso(self, _pin):
        with self._lock:
            self._impulsi.append(time.monotonic())

    def avvia(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            nuovi = self._leggi_demo() if self.demo else self._leggi_sensori()
            with self._lock:
                self.valori.update(nuovi)
            time.sleep(1)

    def _vento(self):
        if not ANEMOMETRO_ATTIVO:
            return None, None
        adesso = time.monotonic()
        with self._lock:
            while self._impulsi and adesso - self._impulsi[0] > 120:
                self._impulsi.popleft()
            istanti = list(self._impulsi)
        medio = sum(1 for t in istanti if adesso - t <= 10) / 10 * KMH_PER_IMPULSO_AL_SECONDO
        # Raffica: la finestra di 3 s con piu' impulsi negli ultimi 2 minuti
        raffica, j = 0, 0
        for i, t in enumerate(istanti):
            while istanti[j] < t - 3:
                j += 1
            raffica = max(raffica, i - j + 1)
        return medio, max(medio, raffica / 3 * KMH_PER_IMPULSO_AL_SECONDO)

    def _leggi_sensori(self):
        v = {}
        if self.bme:
            try:
                v["temperatura"], v["umidita"], v["pressione"] = self.bme.leggi()
            except OSError:
                pass
        if self.ads:
            try:
                v["bottiglia"] = bar_da_tensione(self.ads.volt(0))
                v["direzione"] = direzione_da_tensione(self.ads.volt(1))
            except OSError:
                pass
        v["vento"], v["raffica"] = self._vento()
        return v

    def _leggi_demo(self):
        t = time.monotonic()
        vento = max(0.0, 9 + 6 * math.sin(t / 20) + random.uniform(-2, 2))
        return {
            "temperatura": 18.4 + math.sin(t / 300),
            "umidita": 62 + 3 * math.sin(t / 200),
            "pressione": 1013.2 + 0.3 * math.sin(t / 100),
            "vento": vento,
            "raffica": vento + random.uniform(2, 6),
            "direzione": DIREZIONI[int(t / 30) % 16],
            "bottiglia": 5.5 + 0.5 * math.sin(t / 15),
        }

    def leggi(self):
        with self._lock:
            return dict(self.valori)


def livello_vento(kmh):
    """'ok', 'attenzione', 'stop' oppure None se il vento non e' misurato."""
    if kmh is None:
        return None
    if kmh >= VENTO_STOP_KMH:
        return "stop"
    if kmh >= VENTO_ATTENZIONE_KMH:
        return "attenzione"
    return "ok"
