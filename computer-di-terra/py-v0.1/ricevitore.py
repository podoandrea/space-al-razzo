from dash import Dash, dcc, html, Output, Input
import dash
import plotly.graph_objs as go
import time
import threading
import numpy as np
import pandas as pd
import RPi.GPIO as GPIO
from pyrf24 import RF24, RF24_PA, RF24_DATARATE
import struct

GPIO.setmode(GPIO.BCM)  # Imposta il pinout BCM
avvia_pin = 2  
pausa_pin = 3
reset_pin = 4 
refresh_pin = 5 
avvia_eseguito = False
pausa_eseguito = False
reset_eseguito = False
refresh_eseguito = False

GPIO.setup(avvia_pin, GPIO.IN)
GPIO.setup(pausa_pin, GPIO.IN)  
GPIO.setup(reset_pin, GPIO.IN) 
GPIO.setup(refresh_pin, GPIO.IN)  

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

app = Dash(__name__)
percorso_file_stl = "C:\\Users\\NoOne\\Desktop\\Mighty Esboo (3).stl" # File stl

tempo, in_esecuzione, reset_, tempo_inizio, stato_paracadute = 0.0, False, False, 0.0, False
asse_x = []
asse_y = []
storico_grafici = []
storico_tempi = []

# Funzione per aggiornare il tempo
def aggiorna_tempo():
    global tempo, in_esecuzione, reset_
    while True:
        if in_esecuzione:
            time.sleep(0.1)
            tempo += 0.1

tempo_thread = threading.Thread(target=aggiorna_tempo, daemon=True)
tempo_thread.start()

# Layout dell'applicazione
app.layout = html.Div([
    html.Div(
        style={'display': 'flex', 'justifyContent': 'space-between', 'alignItems': 'flex-start', 'height': '400px'},
        children=[
            # Dynamic Graph
            html.Div(
                style={"width": "50%", "height": "100%", "position": "relative"},
                children=[
                    dcc.Graph(
                        id='grafico-dinamico', 
                        style={'width': '100%', 'height': '100%'},
                        config={'displayModeBar': False},
                        figure={
                            'layout': {
                                'template': 'plotly_dark',  
                                'plot_bgcolor': '#1e1e1e',  
                                'paper_bgcolor': '#121212',  
                                'font': {
                                    'color': '#FFF' 
                                }
                            }
                        }
                    ),  
                    dcc.Checklist(id="checklist-grafici", options=[], value=[], inline=True, 
                        style={'position': 'absolute', 'right': '10px', 'top': '10px', 'display': 'none'})
                ]
            )
        ]
    ),
    # Grafica linea space al
    html.Div(
        html.H1("SPACE AL", style={"font-family":"Orbitron","font-style": "oblique","text-align":"center","line-heigt":"150px"}),
        style={"background-color": '#d2d2d2', "height": "5vh", "width": "99vw"}
    ),

    # Intervallo per aggiornare l'immagine
    dcc.Interval(
        id='interval-component',
        interval=1000,  # Aggiornamento ogni secondo
        n_intervals=0
    ),

    # Sezione cronometro e immagine
    html.Div(
        style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'center', 'marginTop': '20px', "color": "white", 'position': 'relative'}, 
        children=[

            html.H1("Cronometro", style={"fontFamily": "Orbitron"}),
            html.H3(id='display-tempo', children="0.0 secondi"),

            html.Img(
                    id='image',
                    src='https://e7.pngegg.com/pngimages/227/461/png-clipart-military-with-parachute-parachute-parachuting-paratrooper-military-parachute-army-desktop-wallpaper-thumbnail.png',
                    style={
                        'width': '50px',  # Reduce the size to fit better
                        'padding': '10px',
                        'borderRadius': '10px',
                        'boxShadow': '0px 0px 20px red',
                        'transition': 'box-shadow 0.3s ease-in-out',
                        'position': 'absolute',  # Position at the bottom left
                        'bottom': '30px',  # Distance from the bottom of the screen
                        'left': '30px',  # Distance from the left of the screen
                    }
                )
        ]
    ),
    
    # Store per le coordinate
    dcc.Store(id="store-coordinate", data={"x": 0, "y": 0, "alt": 0}),

    # Intervalli separati per grafico, timer e reset
    dcc.Interval(id='intervallo-grafico', interval=2000, n_intervals=0, disabled=True), # per aumentare fluidita da 1000 a 2000
    dcc.Interval(id='intervallo-timer', interval=200, n_intervals=0, disabled=True), # per aumentare fluidita da 100 a 200
    dcc.Store(id='reset-grafico', data=False)
], style={"background-color": "#111111", "height": "97.5vh", "width": "99vw"})



# Funzione per leggere i dati seriali
@app.callback(
    [Output("image", "style"),
    Output("store-coordinate", "data")],
    Input("interval-component", "n_intervals")
)
def leggi_dati_seriali(n_intervals):
    global stato_paracadute
    cordinate = {"x": 0, "y": 0, "alt": 0}
    stile_imagine = { 
                        'boxShadow': '0px 0px 40px lime',
                        'width': '50px',  # Reduce the size to fit better
                        'padding': '10px',
                        'borderRadius': '10px',
                        'boxShadow': '0px 0px 20px red',
                        'transition': 'box-shadow 0.3s ease-in-out',
                        'position': 'absolute',  # Position at the bottom left
                        'bottom': '30px',  # Distance from the bottom of the screen
                        'left': '30px',  # Distance from the left of the screen
                        } # Paracadute aperto (verde)

    try:
        if radio.available():
            buffer = radio.read(32) # Leggi 32 byte
            
            # variabilli di dati in arrivo in tipo int
            pitch = struct.unpack('<i', buffer[0:4])[0]
            print(f"Pitch ricevuto: {pitch}")
            cordinate["y"] = pitch

            # Aspetto il secondo pacchetto
            while not radio.available():
                time.sleep(0.01)

            buffer = radio.read(32)
            roll = struct.unpack('<i', buffer[0:4])[0]
            print(f"Roll ricevuto: {roll}")
            cordinate["x"] = roll

            while not radio.available():
                time.sleep(0.01)

            buffer = radio.read(32)
            alt = struct.unpack('<i', buffer[0:4])[0]
            print(f"Alt ricevuto: {alt}")
            cordinate["alt"] = alt

            while not radio.available():
                time.sleep(0.01)

            buffer = radio.read(32)
            paracadute = struct.unpack('<i', buffer[0:4])[0]
            print(f"Paracadute ricevuto: {paracadute}")
            if  paracadute == 1:
                stato_paracadute = True

            if stato_paracadute == True:
                stile_imagine['boxShadow'] = '0px 0px 40px lime'  # Paracadute aperto (verde)

        time.sleep(0.05)

        print(cordinate)
        return stile_imagine, cordinate
    
    except (ValueError, IndexError) as e:
        print(f"Errore nella conversione dei dati: {e}")
        return stile_imagine, {"x": 0, "y": 0, "alt": 0}


# Funzione per aggiornare il display del cronometro
@app.callback(Output('display-tempo', 'children'), 
    [Input('intervallo-timer', 'n_intervals'),
    Input('reset-grafico', 'data')])
def aggiorna_display(_, __):
    global tempo
    if (reset_):
        tempo = 0.0

    return f"{tempo:.1f} secondi"

# Funzione gestione pulsanti
@app.callback(
    [Output('intervallo-timer', 'disabled'),
     Output('intervallo-grafico', 'disabled'),
     Output('reset-grafico', 'data'),
     Output('checklist-grafici', 'options'),
     Output('checklist-grafici', 'value')],
    Input('interval-component', 'n_intervals')  # Usa un intervallo per controllare periodicamente i pulsanti fisici
)
def gestisci_pulsanti(n_intervals):
    global tempo, in_esecuzione, reset_, tempo_inizio, storico_grafici, storico_tempi, stato_paracadute
    global avvia_eseguito, pausa_eseguito, reset_eseguito, refresh_eseguito

    if GPIO.input(avvia_pin) == GPIO.LOW:
        if not in_esecuzione:
            tempo_inizio = tempo
        in_esecuzione = True
        reset_ = False
        avvia_eseguito = True 
        print("Avvia premuto")
        return [False, False, False, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))]
    else:
        avvia_eseguito = False
        
    if GPIO.input(pausa_pin) == GPIO.LOW:
        pausa_eseguito = True
        in_esecuzione = False
        reset_ = False
        print("Pausa premuto")
        return [True, True, False, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))]
    else:
        pausa_eseguito = False


    if GPIO.input(reset_pin) == GPIO.LOW:
        stato_paracadute = False
        if asse_x and asse_y:
            storico_grafici.append((asse_x.copy(), asse_y.copy()))
            storico_tempi.append((tempo_inizio, tempo))
        tempo, in_esecuzione, reset_ = 0.0, False, True
        reset_eseguito = True
        print("Reset premuto")
        return [True, True, True, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))]
    else:
        reset_eseguito = False

    if GPIO.input(refresh_pin) == GPIO.LOW:
        refresh_eseguito = True
        print("Refresh premuto")
    else:
        refresh_eseguito = False

    return dash.no_update, dash.no_update, dash.no_update, dash.no_update, dash.no_update

# Funzione aggiornamento grafico
@app.callback(
    Output('grafico-dinamico', 'figure'),
    [Input('store-coordinate', 'data'),Input('intervallo-grafico', 'n_intervals'), Input('reset-grafico', 'data'), Input('checklist-grafici', 'value')] # data per usare un valore bollean a diferenza di n_interval per restituire un numero intero
)
def aggiorna_grafico(dati_coordinate, n, reset_, grafici_selezionati):
    global asse_x, asse_y, storico_grafici, tempo

    figura = go.Figure()

    if(reset_):
        asse_x = []
        asse_y = []

        for i in grafici_selezionati:
            print(storico_grafici[i])
            x_data, y_data = storico_grafici[i]
            figura.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines+markers', name=f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)'))

    if in_esecuzione == True:
        assey = dati_coordinate["y"]
        asse_x.append(tempo)  # Usa il tempo come asse X
        asse_y.append(assey)  # Aggiungi il valore Y al grafico
    

    figura.add_trace(go.Scatter(x=asse_x, y=asse_y, mode='lines+markers', name='Dati in tempo reale'))


    # Impostazione del tema scuro
    figura.update_layout(
        template='plotly_dark',  # Imposta il tema scuro
        title='Altitudine',  # Titolo del grafico
        xaxis_title='Tempo(s)',  # Etichetta asse X
        yaxis_title='Altitudine(m)',  # Etichetta asse Y
    )


    
    return figura



if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)

