"""
radio_v13.py
------------
Ricezione via nRF24L01 allineata al firmware del razzo v1.3
(arduino/razzo/razzo.ino), che trasmette:

    canale 100, indirizzo "ABCDE", 250 kbps
    un solo pacchetto per lettura con la struct (int32 little-endian):
        Pitch, Roll, altitudine (cm), paracadute (0/1), Amp (g * 10)

L'Arduino non imposta la dimensione del payload, quindi la libreria RF24
usa quella di default (32 byte) e riempie con zeri i 12 byte dopo la
struct: qui si leggono 32 byte e si usano i primi 20.

Il lettore di computer-di-terra/src/radio_reader.py e' rimasto alla
versione vecchia del protocollo (4 pacchetti, canale 76) e non e' stato
toccato.
"""

import os
import struct

FORMATO = "<5i"  # Pitch, Roll, altitudine, paracadute, Amp
DIMENSIONE_STRUCT = struct.calcsize(FORMATO)  # 20 byte
DIMENSIONE_PAYLOAD = 32

CANALE = int(os.getenv("SPACEAL_RADIO_CHANNEL", 100))
INDIRIZZO = os.getenv("SPACEAL_RADIO_ADDRESS", "ABCDE").encode()
CE_PIN = int(os.getenv("SPACEAL_RADIO_CE_PIN", 25))  # pin fisico 22
CSN_PIN = int(os.getenv("SPACEAL_RADIO_CSN_PIN", 0))  # CE0 = GPIO8


def decodifica(pacchetto: bytes) -> dict:
    """Trasforma il pacchetto radio nel dizionario usato dallo schermo."""
    pitch, roll, alt_cm, para, amp = struct.unpack(
        FORMATO, bytes(pacchetto[:DIMENSIONE_STRUCT])
    )
    return {
        "x": float(roll),
        "y": float(pitch),
        "alt": alt_cm / 100.0,  # il razzo manda centimetri
        "paracadute_aperto": para == 1,
        "acc": amp / 10.0,  # accelerazione totale in g
        "amp": amp,  # valore grezzo (g * 10), serve a RilevatoreCaduta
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
        self.radio.openReadingPipe(1, INDIRIZZO)
        self.radio.startListening()

    def leggi_coordinate(self):
        """Ritorna l'ultimo pacchetto arrivato, oppure None se non c'e' niente."""
        if not self.radio.available():
            return None
        return decodifica(self.radio.read(DIMENSIONE_PAYLOAD))
