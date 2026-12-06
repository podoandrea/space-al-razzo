import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
import serial
import time
import threading

from renderer import renderizza_stl

start = True
# Funzione per leggere i dati dalla porta seriale e aggiornare i grafici
def leggi_dati_seriali():
    try:
        line = ser.readline().decode().strip()
        if line.startswith("Alt ="):
            altitude = float(line.split('=')[1].strip())
            altitude = altitude - 65
            print(altitude)
            if altitude < 0:
                altitude = 0
            return ("alt", altitude)
        elif line.startswith("X ="):
            x_value = float(line.split('=')[1].strip())
            return ("x", x_value)
        elif line.startswith("Y ="):
            y_value = float(line.split('=')[1].strip())
            return ("y", y_value)
        elif line.startswith("Z ="):
            z_value = float(line.split('=')[1].strip())
            return ("z", z_value)
    except (ValueError, IndexError) as e:
        print(f"Errore nella conversione dei dati: {e}")
    return None, None

# Funzione per aggiornare i grafici con nuovi dati
def aggiorna_grafici():
    global start
    while True:
        tipo, valore = leggi_dati_seriali()

        if tipo == "alt" and not start:
            additional_x_data.append(len(additional_x_data))
            additional_y_data.append(valore)
            if len(additional_x_data) > 100:  # Mantiene solo gli ultimi 100 dati
                additional_x_data.pop(0)
                additional_y_data.pop(0)
            additional_line.set_ydata(additional_y_data)
            additional_line.set_xdata(additional_x_data)
            ax_additional.relim()
            ax_additional.autoscale_view()
            canvas_additional.draw()
        elif start:
            start = False
    

        if tipo == "x":
            x_data.append(len(x_data))
            y1_data.append(valore)
            if len(x_data) > 100:  # Mantiene solo gli ultimi 100 dati
                x_data.pop(0)
                y1_data.pop(0)
            line1.set_ydata(y1_data)
            line1.set_xdata(x_data)
            ax1.relim()
            ax1.autoscale_view()
            canvas.draw()

        if tipo == "y":
            y2_data.append(valore)
            if len(x_data) > 100:  # Mantiene solo gli ultimi 100 dati
                y2_data.pop(0)
            line2.set_ydata(y2_data)
            line2.set_xdata(x_data)
            ax2.relim()
            ax2.autoscale_view()
            canvas.draw()

        if tipo == "z":
            y3_data.append(valore)
            if len(x_data) > 100:  # Mantiene solo gli ultimi 100 dati
                y3_data.pop(0)
            line3.set_ydata(y3_data)
            line3.set_xdata(x_data)
            ax3.relim()
            ax3.autoscale_view()
            canvas.draw()

        time.sleep(1)

# Inizializzazione della connessione seriale
ser = serial.Serial('COM6', 9600)

# Creazione della finestra principale
root = tk.Tk()
root.title("Interfaccia grafica")
w, h = root.winfo_screenwidth(), root.winfo_screenheight()
root.geometry("%dx%d+0+0" % (w, h))

# Creazione dei frame per i grafici e per la finestra di rendering
frame_grafico_aggiuntivo = tk.Frame(root, width=400, height=300)
frame_grafico_aggiuntivo.grid(row=0, column=0, sticky="nsew")

frame_grafici = tk.Frame(root)
frame_grafici.grid(row=1, column=0, columnspan=2, sticky="nsew")

frame_text = tk.Frame(root)
frame_text.grid(row=0, column=1, sticky="nsew")

# Creazione del grafico aggiuntivo in alto a sinistra
fig_additional, ax_additional = plt.subplots(figsize=(5, 4))
additional_x_data, additional_y_data = [], []
additional_line, = ax_additional.plot(additional_x_data, additional_y_data, 'b-')

canvas_additional = FigureCanvasTkAgg(fig_additional, master=frame_grafico_aggiuntivo)
canvas_additional.get_tk_widget().pack(fill=tk.BOTH, expand=1)

# Creazione della finestra di testo
label_text = tk.Label(frame_text, text="Ciao", font=("Helvetica", 24))
label_text.pack(expand=True)

# Creazione dei grafici usando Matplotlib
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 5))
x_data, y1_data, y2_data, y3_data = [], [], [], []

line1, = ax1.plot(x_data, y1_data, 'r-')
line2, = ax2.plot(x_data, y2_data, 'g-')
line3, = ax3.plot(x_data, y3_data, 'b-')

canvas = FigureCanvasTkAgg(fig, master=frame_grafici)
canvas.get_tk_widget().pack(fill=tk.BOTH, expand=1)

# Avvio del thread per aggiornare i grafici
grafici_thread = threading.Thread(target=aggiorna_grafici)
grafici_thread.daemon = True
grafici_thread.start()

# Configurazione della griglia
root.grid_rowconfigure(0, weight=1)
root.grid_rowconfigure(1, weight=3)
root.grid_columnconfigure(0, weight=1)
root.grid_columnconfigure(1, weight=1)

root.mainloop()
