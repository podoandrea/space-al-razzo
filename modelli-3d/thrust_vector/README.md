# Modulo TVC — thrust vector control per razzo ad acqua

Generato da [`tools/blender/build_tvc.py`](../../tools/blender/build_tvc.py): modifica i parametri in cima allo script e rilancia con
`blender --python tools/blender/build_tvc.py`.

![TVC](tvc_iso.png)

## Come funziona

Il modulo si avvita sul collo della bottiglia (PCO-1881) al posto del tappo. L'acqua esce da un **ugello fisso** (d = 15 mm) e
attraversa un **tubo deflettore** montato su cardano, con 7 mm di gioco tra ugello e tubo. Il tubo non è in pressione, quindi il
cardano non ha bisogno di guarnizioni. Inclinando il tubo si devia il getto e quindi la direzione del razzo.

| Asse | Attuatore | Collegamento | Rapporto |
|---|---|---|---|
| Pitch (X) | servo X | squadretta incollata/avvitata sull'anello (presa diretta) | 1:1 |
| Yaw (Y) | servo Y | pushrod in filo d = 1 mm, squadretta 12 mm → leva 20 mm | ~0.6:1 |

Escursione verificata senza collisioni: **±15° su entrambi gli assi**. In volo bastano ±5–8°.

## Parti da stampare (PETG consigliato)

| File | Orientamento | Note |
|---|---|---|
| `tvc_base.stl` | bocca del tappo sul piatto | il raccordo a 45° regge la piastra; supporti solo sotto le due lingue delle staffe |
| `tvc_anello.stl` | piatto | — |
| `tvc_deflettore.stl` | estremità inferiore (larga) sul piatto | — |

Il filetto ha 0.35 mm di gioco radiale: fai prima una prova stampando solo il tappo. Perimetri ≥ 4 e infill 100% nel tappo.

## Minuteria

- 2× SG90, meglio **MG90S** (vedi sotto)
- 4× vite M2 autofilettante per i servo, 3× vite M2×8 come perni del cardano (−X e ±Y)
- 1× filo d'acciaio d = 1 mm per il pushrod, con piega a Z alle estremità
- 1× guarnizione piatta da 1.5 mm (camera d'aria di bici) sul fondo del tappo

## Limiti da conoscere

- **Coppia dei servo:** a 5 bar la spinta è circa 170 N. Deviandola di pochi gradi, sul tubo agiscono già diversi N·cm,
  vicino al limite dell'SG90 (1.8 kg·cm), soprattutto sul servo X in presa diretta. Usa gli MG90S e fai prove a pressione crescente.
- **Rampa di lancio:** il tubo di lancio deve passare dentro l'ugello (d 15 mm) e il deflettore (d 19 mm). Il sistema di sgancio
  non può più agganciare il collo della bottiglia: va ripensato per agganciarsi alla piastra.
- **Disaccoppiamento assi:** quando l'anello ruota in pitch, la leva del servo Y si sposta un po'. La piega a Z del pushrod
  assorbe il movimento, ma conviene compensarlo nel firmware.
- Le misure del collo PCO-1881 sono quelle nominali: verificale con il calibro (`THREAD_*` nello script).
