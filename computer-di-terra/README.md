# Computer di terra

Software della stazione di terra di Space AL: riceve la telemetria del razzo (via
radio nRF24L01 o cavo USB) e la mostra in tempo reale. Ogni cartella contiene i file
esattamente come erano in quella versione.

La storia completa delle versioni py-v0.0 - py-v1.0 e' in [`CHANGELOG.md`](CHANGELOG.md).

## Versioni

| Versione | Cosa cambia | Data |
|---|---|---|
| [origini-2025/interfaccia-febbraio-2025](origini-2025/interfaccia-febbraio-2025/) | prima interfaccia in Python | 21/02/2025 |
| [origini-2025/computer-di-terra-settembre-2025](origini-2025/computer-di-terra-settembre-2025/) | computer di terra in un solo file `main.py` | 01/09/2025 |
| [py-v0.0](py-v0.0/ricevitore.py) | primo test di ricezione radio, dati sul terminale | |
| [py-v0.1](py-v0.1/ricevitore.py) | prima dashboard Dash con grafico dell'altitudine e pulsanti GPIO | |
| [py-v0.2](py-v0.2/ricevitore.py) | dashboard Dash con modello 3D STL e ingresso seriale | |
| [py-v0.3](py-v0.3/ricevitore.py) | interfaccia Tkinter con 4 grafici matplotlib | |
| [py-v0.4](py-v0.4/ricevitore.py) | versione ibrida Tkinter + Plotly, radio con pigpio/nrf24 | |
| [py-v1.0](py-v1.0/) | riscrittura in un pacchetto a moduli (`src/`), con il protocollo dei dati in `docs/` | |
| [valigetta-os](valigetta-os/) | sperimentale (il diario del progetto e' in `PERCORSO.md`): schermo a tutto schermo con pygame, avvio all'accensione del Raspberry | os-v0.3, 06/10/2026 |
| [valigetta-raspberry](valigetta-raspberry/) | **versione attuale** da copiare sul Raspberry: schermo intero, checklist, comandi all'ogiva, meteo | os-v0.5, 24/10/2026, per firmware v1.6 |

Le versioni da py-v0.0 a py-v1.0 sono state salvate tutte insieme il 21/06/2026: la
loro data originale non e' nota.

## Quale usare

- **Valigetta sul Raspberry Pi (consigliata):** [`valigetta-raspberry/`](valigetta-raspberry/).
  Il suo README spiega come preparare la microSD, copiare la cartella e installare.
  Funziona con il firmware del razzo v1.6 (e, cambiando un'impostazione, con la v1.5).
- **Dashboard nel browser, su PC o Raspberry:** [`py-v1.0/`](py-v1.0/).

```bash
cd py-v1.0
pip install -r requirements.txt
python src/app.py
```

Poi apri `http://127.0.0.1:8050` nel browser.

Attenzione: py-v1.0 non legge il formato dati del firmware attuale: canale, indirizzo,
velocita' e pacchetto radio sono diversi. Per il razzo di oggi usa la valigetta.
