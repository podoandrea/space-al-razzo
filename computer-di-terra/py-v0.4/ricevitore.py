import pigpio
from nrf24 import *
import struct
import time
import threading
import tkinter as tk
from tkinter import filedialog
from collections import deque

import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.io as pio

# ---------------- NRF24 SETUP ---------------- #

pi = pigpio.pi()
if not pi.connected:
    print("Pigpio non connesso")
    exit()

nrf = NRF24(pi, ce=25, payload_size=32, channel=100,
           data_rate=RF24_DATA_RATE.RATE_250KBPS, pa_level=RF24_PA.MIN)

nrf.set_address_bytes(5)
nrf.open_reading_pipe(RF24_RX_ADDR.P1, "ABCDE")

# ---------------- VARIABILI GLOBALI ---------------- #

pitch_value = 0
roll_value = 0
acc_value = 0.0
parachute_open = False

history_len = 200
pitch_hist = deque([0]*history_len, maxlen=history_len)
roll_hist = deque([0]*history_len, maxlen=history_len)
acc_hist = deque([0]*history_len, maxlen=history_len)

# ---------------- THREAD RADIO ---------------- #

def radio_loop():
    global pitch_value, roll_value, acc_value, parachute_open

    while True:
        if nrf.data_ready():
            payload = nrf.get_payload()

            try:
                if len(payload) >= 13:
                    pitch_value, roll_value, acc_value, parachute_open = struct.unpack("<ii f ?", bytes(payload[:13]))
                else:
                    pitch_value, roll_value = struct.unpack("<ii", bytes(payload[:8]))
            except:
                pass

        time.sleep(0.05)

# ---------------- PLOTLY SETUP ---------------- #

fig = make_subplots(
    rows=2, cols=2,
    subplot_titles=("Accelerazione", "Pitch", "Roll"),
    specs=[[{"colspan": 2}, None],
           [{}, {}]]
)

trace_acc = go.Scatter(y=list(acc_hist), mode="lines", name="Accelerazione")
trace_pitch = go.Scatter(y=list(pitch_hist), mode="lines", name="Pitch")
trace_roll = go.Scatter(y=list(roll_hist), mode="lines", name="Roll")

fig.add_trace(trace_acc, row=1, col=1)
fig.add_trace(trace_pitch, row=2, col=1)
fig.add_trace(trace_roll, row=2, col=2)

fig.update_layout(
    template="plotly_dark",
    height=700,
    title="Telemetria Live",
    showlegend=False
)

pio.renderers.default = "browser"
fig.show()

# ---------------- GUI TKINTER ---------------- #

root = tk.Tk()
root.attributes("-fullscreen", True)
root.configure(bg="black")

root.bind("<Escape>", lambda e: root.destroy())

parachute_label = tk.Label(root, text="PARACADUTE", font=("Helvetica", 40, "bold"),
                           bg="black", fg="red")
parachute_label.pack(pady=20)

frame_values = tk.Frame(root, bg="black")
frame_values.pack()

pitch_box = tk.Label(frame_values, text="PITCH\n0", font=("Helvetica", 60),
                     bg="black", fg="white", width=10)
pitch_box.pack(side="left", padx=100)

roll_box = tk.Label(frame_values, text="ROLL\n0", font=("Helvetica", 60),
                    bg="black", fg="white", width=10)
roll_box.pack(side="left", padx=100)

# ---------------- AGGIORNAMENTO GUI + GRAFICI ---------------- #

def update_gui():

    def colorize(val):
        return "lime" if -3 <= val <= 3 else "red"

    pitch_box.config(text=f"PITCH\n{pitch_value}", fg=colorize(pitch_value))
    roll_box.config(text=f"ROLL\n{roll_value}", fg=colorize(roll_value))
    parachute_label.config(fg="lime" if parachute_open else "red")

    pitch_hist.append(pitch_value)
    roll_hist.append(roll_value)
    acc_hist.append(acc_value)

    # Aggiornamento Plotly
    fig.data[0].y = list(acc_hist)
    fig.data[1].y = list(pitch_hist)
    fig.data[2].y = list(roll_hist)

    root.after(100, update_gui)

# ---------------- START ---------------- #

threading.Thread(target=radio_loop, daemon=True).start()
update_gui()
root.mainloop()
