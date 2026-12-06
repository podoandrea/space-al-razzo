from dash import Dash, dcc, html, Output, Input
from pyrf24 import RF24, RF24_PA_MAX, RF24_1MBPS
import dash
import plotly.graph_objs as go
import time
import threading
import numpy as np
import pandas as pd
import RPi.GPIO as GPIO
import base64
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
# GPIO.setup(pausa_pin, GPIO.IN)  
# GPIO.setup(reset_pin, GPIO.IN) 
# GPIO.setup(refresh_pin, GPIO.IN)

radio = RF24(22, 24)  # CE=GPIO22, CSN=CE0 (GPIO8)
radio.begin()
radio.setPayloadSize(32)               # Pacchetti da 32 byte
radio.setChannel(76)
radio.setDataRate(RF24_1MBPS)
radio.set_pa_level(RF24_PA_MAX)
radio.openReadingPipe(1, b"00001")
radio.startListening()

print("In ascolto...")

# funzione per convertire immagini in base64
def immagine_in_base64(percorso):
    with open(percorso, "rb") as f:
        return base64.b64encode(f.read()).decode()
    
sfondo_b64 = immagine_in_base64("C:\\Users\\NoOne\\Desktop\\SFONDO.png")
aereo_b64 = immagine_in_base64("C:\\Users\\NoOne\\Desktop\\aereo.png")

app = Dash(__name__)


# Variabili globali
tempo, in_esecuzione, reset_, tempo_inizio, stato_paracadute = 0.0, False, False, 0.0, False
asse_x = []
asse_y = []
storico_grafici = []
storico_tempi = []
dimensione = 120
dim_razzo = 50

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
        html.H1("SPACE AL", style={"font-family": "Orbitron", "font-style": "oblique", "text-align": "center", "line-heigt": "150px"}),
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
                    'width': '50px',
                    'padding': '10px',
                    'borderRadius': '10px',
                    'boxShadow': '0px 0px 20px red',
                    'transition': 'box-shadow 0.3s ease-in-out',
                    'position': 'absolute',
                    'bottom': '30px',
                    'left': '30px',
                }
            )
        ]
    ),

    # contenitore HUD in basso a sinistra
    html.Div([
        html.Div(id="contenitore-beccheggio", style={"margin": "5px"}),
        html.Div(id="contenitore-rollio", style={"margin": "5px"})
    ], style={
        "position": "fixed",
        "bottom": "10px",
        "left": "10px",
        "display": "flex",
        "gap": "10px"
        }),

    # Store per le coordinate
    dcc.Store(id="store-coordinate", data={"x": 0, "y": 0, "alt": 0}),

    # Intervalli separati per grafico, timer e reset
    dcc.Interval(id='intervallo-grafico', interval=2000, n_intervals=0, disabled=True),
    dcc.Interval(id='intervallo-timer', interval=200, n_intervals=0, disabled=True),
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
        'width': '50px',
        'padding': '10px',
        'borderRadius': '10px',
        'boxShadow': '0px 0px 20px red',
        'transition': 'box-shadow 0.3s ease-in-out',
        'position': 'absolute',
        'bottom': '30px',
        'left': '30px',
    }

    try:
        if radio.available():
            buffer = radio.read(32)

            pitch = struct.unpack('<i', buffer[0:4])[0]
            print(f"Pitch ricevuto: {pitch}")
            cordinate["y"] = pitch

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
            if paracadute == 1:
                stato_paracadute = True

            if stato_paracadute == True:
                stile_imagine['boxShadow'] = '0px 0px 40px lime'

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

# funzione generica per creare indicatore
def crea_indicatore(etichetta, angolo, modalita="beccheggio"):
    testo = f"{etichetta}: {angolo}°"
    stile_box = {
        "text-align": "center",
        "padding": "3px",
        "border-radius": "4px",
        "margin-bottom": "3px",
        "font-size": "12px",
        "color": "white",
        "background-color": "green" if angolo == 0 else "#555"
    }

    # trasformazione aereo
    if modalita == "beccheggio":
        trasformazione = f"translate(-50%, -50%) translateY({angolo}px)"
    else:  # rollio
        trasformazione = f"translate(-50%, -50%) rotate({angolo}deg)"

    return html.Div([
        html.Div(testo, style=stile_box),
        html.Div([
            html.Img(src=f"data:image/png;base64,{sfondo_b64}",
                     style={"position": "absolute", "top": "0", "left": "0",
                            "width": f"{dimensione}px", "height": f"{dimensione}px"}),
            html.Img(src=f"data:image/png;base64,{aereo_b64}",
                     style={"position": "absolute", "top": "50%", "left": "50%",
                            "width": f"{dim_razzo}px", "height": f"{dim_razzo}px",
                            "transform": trasformazione,
                            "transform-origin": "center center"})
        ], style={"position": "relative", "width": f"{dimensione}px", "height": f"{dimensione}px"})
    ])

# Funzione per creare indicatori di pitch e roll
@app.callback(
    Output("contenitore-beccheggio", "children"),
    Output("contenitore-rollio", "children"),
    Input("store-coordinate", "data")
)
def aggiorna_indicatori_da_store(data):
    # prendi i dati dal dcc.Store
    beccheggio = data.get("y", 0)   # puoi mappare come preferisci
    rollio = data.get("x", 0)

    indicatore_beccheggio = crea_indicatore("Beccheggio", beccheggio, modalita="beccheggio")
    indicatore_rollio = crea_indicatore("Rollio", rollio, modalita="rollio")
    return indicatore_beccheggio, indicatore_rollio

# Funzione gestione pulsanti
@app.callback(
    [Output('intervallo-timer', 'disabled'),
     Output('intervallo-grafico', 'disabled'),
     Output('reset-grafico', 'data'),
     Output('checklist-grafici', 'options'),
     Output('checklist-grafici', 'value')],
    Input('interval-component', 'n_intervals')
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
    [Input('store-coordinate', 'data'), Input('intervallo-grafico', 'n_intervals'), Input('reset-grafico', 'data'), Input('checklist-grafici', 'value')]
)
def aggiorna_grafico(dati_coordinate, n, reset_, grafici_selezionati):
    global asse_x, asse_y, storico_grafici, tempo

    figura = go.Figure()

    if (reset_):
        asse_x = []
        asse_y = []

        for i in grafici_selezionati:
            print(storico_grafici[i])
            x_data, y_data = storico_grafici[i]
            figura.add_trace(go.Scatter(x=x_data, y=y_data, mode='lines+markers', name=f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)'))

    if in_esecuzione == True:
        assey = dati_coordinate["y"]
        asse_x.append(tempo)
        asse_y.append(assey)

    figura.add_trace(go.Scatter(x=asse_x, y=asse_y, mode='lines+markers', name='Dati in tempo reale'))

    figura.update_layout(
        template='plotly_dark',
        title='Altitudine',
        xaxis_title='Tempo(s)',
        yaxis_title='Altitudine(m)',
    )

    return figura

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
    pass
