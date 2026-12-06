from dash import Dash, dcc, html, Output, Input
import dash
import plotly.graph_objs as go
import serial 
import time
import threading

app = Dash(__name__)
ser = serial.Serial('COM6', 9600, timeout=1)  # Porta seriale

tempo, in_esecuzione = 0.0, False
asse_x = []
asse_y = []

def leggi_dati_seriali():
    cordinate = {"x": 0, "y": 0, "alt": 0}
    line = ser.readline().decode().strip()  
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
        
        return cordinate
    except (ValueError, IndexError) as e:
        print(f"Errore nella conversione dei dati: {e}")
        return cordinate
    
app.layout = html.Div([
    # Grafico posizionato in alto a destra
    dcc.Graph(id='grafico-dinamico', style={'width': '50%', 'height': '400px', 'position': "absolute", 'top': "10px", 'right': "10px"}),  
    
    # Intervalli separati per grafico e timer
    dcc.Interval(id='intervallo-grafico', interval=1000, n_intervals=0, disabled=True),  # Intervallo per il grafico
    dcc.Interval(id='intervallo-timer', interval=100, n_intervals=0, disabled=True),  # Intervallo per il cronometro

    # Timer e pulsanti centrati
    html.Div(
        style={'display': 'flex', 'flexDirection': 'column', 'alignItems': 'center', 'marginTop': '450px'}, 
        children=[
            html.H1("Cronometro"),
            html.H3(id='display-tempo', children="0.0 secondi"),
            html.Div([
                html.Button("Avvia", id='avvia', n_clicks=0, style={'padding': '10px 20px'}),
                html.Button("Pausa", id='pausa', n_clicks=0, style={'padding': '10px 20px'}),
                html.Button("Reset", id='reset', n_clicks=0, style={'padding': '10px 20px'})
            ], style={'display': 'flex', 'gap': '10px', 'marginTop': '10px'})
        ]
    )
])

def aggiorna_tempo():
    global tempo, in_esecuzione
    while True:
        if in_esecuzione:
            time.sleep(0.1)
            tempo += 0.1

tempo_thread = threading.Thread(target=aggiorna_tempo, daemon=True)
tempo_thread.start()

# Funzione per aggiornare il display del cronometro
@app.callback(Output('display-tempo', 'children'), Input('intervallo-timer', 'n_intervals'))
def aggiorna_display(_):
    return f"{tempo:.1f} secondi"

@app.callback(
    [Output('intervallo-timer', 'disabled'),
     Output('intervallo-grafico', 'disabled')],
    [Input('avvia', 'n_clicks'), Input('pausa', 'n_clicks'), Input('reset', 'n_clicks')]
)
def gestisci_pulsanti(avvia, pausa, reset):
    global tempo, in_esecuzione
    ctx = dash.callback_context.triggered[0]['prop_id'].split('.')[0] if dash.callback_context.triggered else ''
    
    if ctx == 'avvia': 
        in_esecuzione = True
        return [False, False]  # Abilita sia il timer che il grafico
    elif ctx == 'pausa': 
        in_esecuzione = False
        return [True, True]  # Disabilita sia il timer che il grafico  
    elif ctx == 'reset': 
        print("ciao")
        tempo, in_esecuzione = 0.0, False
        asse_x.clear()
        asse_y.clear()
        return [True, True, go.Figure(data=[go.Scatter(x=0, y=0, mode='lines+markers')])]

    return dash.no_update, dash.no_update 

@app.callback(
    Output('grafico-dinamico', 'figure'),
    Input('intervallo-grafico', 'n_intervals')
)
def aggiorna_grafico(n):
    if in_esecuzione:
        datiSeriali = leggi_dati_seriali()
        asse_x.append(tempo)  # Usa il tempo come asse X
        asse_y.append(datiSeriali["y"])  # Aggiungi il valore Y al grafico
    figura = go.Figure(data=[go.Scatter(x=asse_x, y=asse_y, mode='lines+markers')])
    return figura

if __name__ == '__main__':
    app.run_server(debug=True, use_reloader=False)
