"""
radio_v13.py
------------
Ricezione via nRF24L01 allineata al firmware del razzo v1.3, v1.4 e v1.5
(arduino/razzo/razzo.ino), che trasmette:

    canale 100, indirizzo "ABCDE", 250 kbps
    un solo pacchetto per lettura con la struct (int32 little-endian):
        Pitch, Roll, altitudine (cm), paracadute (0/1), Amp (g * 10)
    e, da v1.4, un sesto intero "stato" con i bit dei sensori (STATO_*).
    Con v1.3 quel campo arriva a 0 (riempimento), cioe' "sconosciuto".
    Da v1.5 i bit 8-15 contengono la versione (15) e ci sono i bit di
    lancio e apogeo; "paracadute = 1" resta attivo fino allo spegnimento.

Fino alla v1.5 l'Arduino non imposta la dimensione del payload, quindi la
libreria RF24 usa quella di default (32 byte) e riempie con zeri i byte
dopo la struct.

Dalla v1.6 la radio usa payload dinamici e la valigetta puo' COMANDARE il
razzo: il comando (4 byte: 'S' 'P' comando sequenza) viaggia nella
risposta automatica (ACK) a ogni pacchetto del razzo, quindi non serve
cambiare verso alla radio. Un comando resta in coda per DURATA_COMANDO_S
secondi; il razzo lo esegue una volta sola (sequenza). Con
SPACEAL_RADIO_COMANDI=0 si torna al protocollo della v1.5.

Il lettore di computer-di-terra/src/radio_reader.py e' rimasto alla
versione vecchia del protocollo (4 pacchetti, canale 76) e non e' stato
toccato.
"""

import os
import struct
import time

FORMATO = "<6i"  # Pitch, Roll, altitudine, paracadute, Amp, stato (v1.4)
DIMENSIONE_STRUCT = struct.calcsize(FORMATO)  # 24 byte
DIMENSIONE_PAYLOAD = 32

# Bit del campo "stato" (uguali a razzo.ino)
STATO_MPU_OK = 1
STATO_BMP_OK = 2   # altimetro trovato (v1.4: BMP180, v1.5: MS5611)
STATO_LANCIO = 4   # v1.5: lancio rilevato
STATO_APOGEO = 8   # v1.5: paracadute aperto dall'apogeo del barometro
STATO_OGIVA_LIBERA = 16  # v1.6: servo dell'ogiva in posizione libera
STATO_APOGEO_ACC = 32    # v1.6: paracadute aperto dall'accelerometro
STATO_ACC_SATURO = 64    # v1.6: in spinta l'accelerometro ha superato 16 g
STATO_V14 = 0x80

# Comandi verso il razzo (v1.6), uguali a razzo.ino
CMD_NESSUNO = 0
CMD_CHIUDI = 1  # blocca l'ogiva (il razzo lo rifiuta dopo il lancio)
CMD_APRI = 2    # libera l'ogiva (in volo vale come apertura del paracadute)
DURATA_COMANDO_S = 2.0
COMANDI_ATTIVI = os.getenv("SPACEAL_RADIO_COMANDI", "1") == "1"


def versione_firmware(stato):
    """13, 14, 15... ricavata dal campo stato (13 = v1.3, che non lo manda)."""
    if not stato & STATO_V14:
        return 13
    return (stato >> 8) & 0xFF or 14

CANALE = int(os.getenv("SPACEAL_RADIO_CHANNEL", 100))
INDIRIZZO = os.getenv("SPACEAL_RADIO_ADDRESS", "ABCDE").encode()
CE_PIN = int(os.getenv("SPACEAL_RADIO_CE_PIN", 25))  # pin fisico 22
CSN_PIN = int(os.getenv("SPACEAL_RADIO_CSN_PIN", 0))  # CE0 = GPIO8


def decodifica(pacchetto: bytes) -> dict:
    """Trasforma il pacchetto radio nel dizionario usato dallo schermo."""
    pitch, roll, alt_cm, para, amp, stato = struct.unpack(
        FORMATO, bytes(pacchetto[:DIMENSIONE_STRUCT]).ljust(DIMENSIONE_STRUCT, bytes(1))
    )
    return {
        "x": float(roll),
        "y": float(pitch),
        "alt": alt_cm / 100.0,  # il razzo manda centimetri
        "paracadute_aperto": para == 1,
        "acc": amp / 10.0,  # accelerazione totale in g
        "amp": amp,  # valore grezzo (g * 10), serve a RilevatoreCaduta
        "stato": stato,  # bit STATO_*; 0 = firmware v1.3 (sensori non verificabili)
    }


class RilevatoreCaduta:
    """
    Copia esatta della regola con cui il firmware v1.3 apre il paracadute
    (razzo.ino, righe 112-128), applicata ai valori di Amp ricevuti.

    Il razzo manda "paracadute = 1" in un solo pacchetto: se quello va
    perso, la stazione di terra se ne accorge lo stesso rifacendo il
    calcolo, perche' Amp arriva in ogni pacchetto.

    Nel firmware, dopo delay(500) il controllo "< -3" usa lo stesso
    valore di Amp gia' letto, quindi la condizione reale e' solo "< -9".
    """

    def __init__(self):
        self.memoria = 0

    def aggiorna(self, amp: int) -> bool:
        """Ritorna True se con questo valore il razzo apre il paracadute."""
        if amp - self.memoria > 0:
            self.memoria = amp
        elif amp - self.memoria < -9:
            self.memoria = 0
            return True
        return False


class RadioV13:
    def __init__(self):
        try:
            from pyrf24 import RF24, RF24_250KBPS
        except ImportError:
            raise RuntimeError(
                "pyrf24 non installato: la radio funziona solo sul Raspberry Pi. "
                "Sul PC usa SPACEAL_INPUT_MODE=demo"
            ) from None

        self.radio = RF24(CE_PIN, CSN_PIN)
        if not self.radio.begin():
            raise RuntimeError("Modulo nRF24L01 non risponde: controlla i collegamenti SPI")
        self.radio.setPayloadSize(DIMENSIONE_PAYLOAD)
        self.radio.setChannel(CANALE)
        self.radio.setDataRate(RF24_250KBPS)
        if COMANDI_ATTIVI:  # v1.6: come il razzo
            self.radio.enableDynamicPayloads()
            self.radio.enableAckPayload()
        self.radio.openReadingPipe(1, INDIRIZZO)
        self.radio.startListening()
        self._comando = (CMD_NESSUNO, 0)
        self._comando_fino = 0.0
        self._sequenza = 0
        self._caricato = None  # cosa c'e' adesso nella coda delle risposte

    def invia_comando(self, comando):
        """Mette il comando nelle prossime risposte al razzo (v1.6)."""
        if not COMANDI_ATTIVI:
            return False
        self._sequenza = self._sequenza % 255 + 1  # 1..255: 0 e' "nessun comando"
        self._comando = (comando, self._sequenza)
        self._comando_fino = time.monotonic() + DURATA_COMANDO_S
        return True

    def _aggiorna_risposta(self):
        """La coda delle risposte contiene sempre e solo il comando attuale:
        scaduto il tempo torna "nessun comando", cosi' un razzo acceso dopo
        non riceve un comando vecchio."""
        if not COMANDI_ATTIVI:
            return
        voluto = self._comando if time.monotonic() < self._comando_fino else (CMD_NESSUNO, 0)
        if voluto != self._caricato:
            self.radio.flush_tx()
            self.radio.writeAckPayload(1, bytes([ord("S"), ord("P"), voluto[0], voluto[1]]))
            self._caricato = voluto

    def leggi_coordinate(self):
        """Ritorna l'ultimo pacchetto arrivato, oppure None se non c'e' niente."""
        self._aggiorna_risposta()
        if not self.radio.available():
            return None
        if COMANDI_ATTIVI:
            dati = self.radio.read(self.radio.getDynamicPayloadSize())
            self._caricato = None  # la risposta e' partita con questo pacchetto: ricaricala
            self._aggiorna_risposta()
        else:
            dati = self.radio.read(DIMENSIONE_PAYLOAD)
        return decodifica(dati)
