from dash import Dash, dcc, html, Output, Input, State
import dash
import dash_vtk
import vtk
from dash_vtk.utils import to_mesh_state
import plotly.graph_objs as go
import serial 
import time
import threading
import numpy as np
import pandas as pd


app = Dash(__name__)
ser = serial.Serial('COM6', 9600, timeout=5) 
percorso_file_stl = "C:\\Users\\NoOne\\Desktop\\Mighty Esboo (3).stl" # File stl

tempo, in_esecuzione, reset_, tempo_inizio, stato_paracadute = 0.0, False, False, 0.0, False
asse_x = []
asse_y = []
storico_grafici = []
storico_tempi = []



# Funzione per ottenere lo stato del modello STL
def ottieni_stato_stl(file_stl, inclinazione_x, inclinazione_y):
    lettore_stl = vtk.vtkSTLReader()
    lettore_stl.SetFileName(file_stl)
    lettore_stl.Update()

    trasformazione = vtk.vtkTransform()

    trasformazione.RotateX(inclinazione_x)
    trasformazione.RotateY(inclinazione_y)

    filtro_trasformazione = vtk.vtkTransformPolyDataFilter()
    filtro_trasformazione.SetInputConnection(lettore_stl.GetOutputPort())
    filtro_trasformazione.SetTransform(trasformazione)
    filtro_trasformazione.Update()

    dataset = filtro_trasformazione.GetOutput()
    return to_mesh_state(dataset)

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
            # STL Viewer
            html.Div(
                style={"width": "50%", "height": "100%", "background-color": "black"},
                children=[
                    dcc.Store(id="store-inclinazione", data={"x": 0, "y": 0}),
                    dash_vtk.View(
                        background=[0.066, 0.066, 0.066], # colore backgrond file stl
                        children=[
                            dash_vtk.GeometryRepresentation(
                            dash_vtk.Mesh(id="stl-mesh", state=ottieni_stato_stl(percorso_file_stl, 0, 0))
                            )
                        ]
                    ),
                    dcc.Interval(id="stl-component", interval=1000, n_intervals=0),# interval 100 a 1000 per rendere piu fluido
                ]
            ),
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

    # Sezione cronometro e bottoni e immagine
    html.Div(
        style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'center', 'marginTop': '20px', "color": "white", 'position': 'relative'}, 
        children=[

            html.H1("Cronometro", style={"fontFamily": "Orbitron"}),
            html.H3(id='display-tempo', children="0.0 secondi"),
            html.Div([
                html.Button("Avvia", id='avvia', n_clicks=0, style={'padding': '10px 20px', 'marginBottom': '10px', 'borderRadius': '1000px', 'border': '2px solid white', 'backgroundColor':'black', 'color': 'white'}), 
                html.Button("Pausa", id='pausa', n_clicks=0, style={'padding': '10px 20px', 'marginBottom': '10px', 'borderRadius': '1000px', 'border': '2px solid white', 'backgroundColor':'black', 'color': 'white'}),
                html.Button("Reset", id='reset', n_clicks=0, style={'padding': '10px 20px', 'marginBottom': '10px', 'borderRadius': '1000px', 'border': '2px solid white', 'backgroundColor':'black', 'color': 'white'}),
                html.Button("Refresh", id='Refresh', n_clicks=0, style={'padding': '10px 20px', 'marginBottom': '10px', 'borderRadius': '1000px', 'border': '2px solid white', 'backgroundColor':'black', 'color': 'white'})

            ], style={'display': 'flex', 'gap': '10px', 'marginTop': '10px'}),
            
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
    line = ser.readline().decode().strip()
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
        res = line.split(";")
        if "Alt =" in line:
            altitude = float(res[0].split('=')[1].strip())
            if altitude < 0:
                altitude = 0
            cordinate["alt"] = altitude

        if "X =" in line:
            x_value = float(res[1].split('=')[1].strip())
            cordinate['x'] = x_value

        if "Y =" in line:
            y_value = float(res[2].split('=')[1].strip())
            cordinate['y'] = y_value

        if "Pr1" in line: # Se il paracadute è aperto (Pr paracadute, 1 aperto)
            stato_paracadute = True

        if stato_paracadute == True:
            stile_imagine['boxShadow'] = '0px 0px 40px lime'  # Paracadute aperto (verde)

        print(cordinate)
        return stile_imagine, cordinate
    
    except (ValueError, IndexError) as e:
        print(f"Errore nella conversione dei dati: {e}")
        return stile_imagine, {"x": 0, "y": 0, "alt": 0}

# Funzione per aggiornare la posizione del modello STL
@app.callback(
    Output("stl-mesh", "state"),
    [Input("stl-component", "n_intervals"),
    Input("store-coordinate", "data")],
    State("store-inclinazione", "data")
)
def aggiorna_stato_stl(stl,dati_coordinate,inclinazione):
    assex = dati_coordinate["x"]
    assey = dati_coordinate["y"]

    print(assex)
    return ottieni_stato_stl(percorso_file_stl, assex, assey)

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
    [Input('avvia', 'n_clicks'), Input('pausa', 'n_clicks'), Input('reset', 'n_clicks'), Input('Refresh', 'n_clicks')],
)
def gestisci_pulsanti(avvia, pausa, reset, refresh):
    global tempo, in_esecuzione, reset_, tempo_inizio, storico_grafici, storico_tempi, stato_paracadute
    ctx = dash.callback_context.triggered[0]['prop_id'].split('.')[0] if dash.callback_context.triggered else ''
    
    if ctx == 'avvia': 
        if not in_esecuzione:
            tempo_inizio = tempo
        in_esecuzione = True
        reset_ = False
        return [False, False, False, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))]
    elif ctx == 'pausa': 
        in_esecuzione = False
        reset_ = False
        return [True, True, False, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))]
    elif ctx == 'reset':
        stato_paracadute = False
        if asse_x and asse_y:
            storico_grafici.append((asse_x.copy(), asse_y.copy()))
            storico_tempi.append((tempo_inizio, tempo))
        tempo, in_esecuzione, reset_ = 0.0, False, True
        return [True, True, True, [{'label': f'Lancio {i+1} ({storico_tempi[i][1]:.1f}s)', 'value': i} for i in range(len(storico_grafici))], list(range(len(storico_grafici)))] 
    elif ctx == 'Refresh':
        print("Refresh")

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
        print("reset")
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
    app.run_server(debug=True, use_reloader=False)

