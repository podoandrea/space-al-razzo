# Space AL - razzo ad acqua autonomo

Codice, modelli 3D e hardware di **Space AL**, il razzo ad acqua autonomo progettato e
costruito da Andrea Podo dal 2023: stabilizzazione con servomotori, telemetria radio,
paracadute automatico e una stazione di terra che mostra i dati in tempo reale.

Sito del progetto: [spaceal.it](https://spaceal.it)

## Cartelle

| Cartella | Cosa contiene | Versione attuale |
|---|---|---|
| [`firmware-razzo/`](firmware-razzo/) | firmware Arduino del razzo, una cartella per ogni versione | v1.6 |
| [`computer-di-terra/`](computer-di-terra/) | software della stazione di terra, una cartella per ogni versione | py-v1.0 e valigetta-raspberry |
| [`modelli-3d/`](modelli-3d/) | gli ultimi pezzi da stampare: STL e script che li generano | - |
| [`hardware/`](hardware/) | componenti, collegamenti e scheda avionica (PCB) | PCB v3 |

Ogni cartella ha il suo README. Le cartelle delle versioni contengono i file
esattamente come erano in quella versione, senza modifiche.

## Come funziona il sistema

```
        RAZZO (Arduino)                              STAZIONE DI TERRA
 +---------------------------------+          +------------------------------+
 | MPU6050  -> pitch, roll, accel. |          | Raspberry Pi / PC            |
 | altimetro -> quota              |  radio   |  nRF24L01  (radio)           |
 | 2 servo  -> stabilizzazione     | -------> |     oppure                   |
 | 1 servo  -> paracadute          |  2.4 GHz |  cavo USB  (seriale)         |
 | nRF24L01 -> telemetria          |          |  -> grafici e stato del volo |
 +---------------------------------+          +------------------------------+
```

1. **In rampa** il razzo legge i sensori e trasmette pitch, roll, quota, stato del
   paracadute e accelerazione.
2. **Al lancio** si attiva la stabilizzazione: i servo correggono l'assetto.
3. **All'apogeo** il firmware apre il paracadute e lo comunica a terra.
4. **A terra** la stazione mostra i dati in tempo reale e salva lo storico dei lanci.

## Autore

Andrea Podo - [spaceal.it](https://spaceal.it) - [GitHub](https://github.com/podoandrea)
