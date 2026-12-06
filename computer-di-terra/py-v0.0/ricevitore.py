
from pyrf24 import RF24, RF24_PA, RF24_DATARATE
import time
import struct

# Setup radio
radio = RF24(22, 0)  # CE=GPIO22, CSN=CE0 (GPIO8)
radio.begin()
radio.set_payload_size(32)               # Pacchetti da 32 byte
radio.set_channel(76)
radio.set_data_rate(RF24_DATARATE.RF24_1MBPS)
radio.set_pa_level(RF24_PA.LOW)
radio.open_reading_pipe(1, b"00001")
radio.start_listening()

print("In ascolto...")

while True:
    if radio.available():
        buffer = radio.read(32) # Leggi 32 byte
        
        # Estraggo solo i primi 4 byte validi come INT
        pitch = struct.unpack('<i', buffer[0:4])[0]
        print(f"Pitch ricevuto: {pitch}")

        # Aspetto il secondo pacchetto
        while not radio.available():
            time.sleep(0.01)

        buffer = radio.read(32)
        roll = struct.unpack('<i', buffer[0:4])[0]
        print(f"Roll ricevuto: {roll}")

        while not radio.available():
            time.sleep(0.01)

        buffer = radio.read(32)
        alt = struct.unpack('<i', buffer[0:4])[0]
        print(f"Alt ricevuto: {alt}")

        while not radio.available():
            time.sleep(0.01)

        buffer = radio.read(32)
        paracadute = struct.unpack('<i', buffer[0:4])[0]
        print(f"Paracadute ricevuto: {paracadute}")

    time.sleep(0.05)

