# Modelli 3D

Gli ultimi pezzi da stampare del razzo. Ogni cartella ha l'STL pronto per lo slicer e
lo script che lo genera, cosi' le misure si possono cambiare e il pezzo rigenerare.

| Cartella | Pezzo | Generato con |
|---|---|---|
| [`sgancio_paracadute/`](sgancio_paracadute/) | baia, ogiva e molla stampata dello sgancio del paracadute (ottobre 2026) | script per Autodesk Fusion |
| [`thrust_vector/`](thrust_vector/) | modulo TVC: deviazione del getto con due servo (novembre 2026) | script per Blender (`build_tvc.py`) |
| [`porta_pinne_modulare/`](porta_pinne_modulare/) | porta-pinne con pinne sostituibili (consigliato) | script per Autodesk Fusion |
| [`porta_pinne/`](porta_pinne/) | porta-pinne in un pezzo unico | script per Autodesk Fusion |
| [`anelli_prova/`](anelli_prova/) | anelli per provare il diametro del foro sulla bottiglia | script per Autodesk Fusion |
| [`progetti-3mf/`](progetti-3mf/) | progetti salvati in 3MF: `nuovs orgiva.3mf` (ogiva e baia dello sgancio, 23/10/2026) e `pinne razzo.3mf` (11/10/2026) | - |

Il modulo TVC ha il suo README in [`thrust_vector/`](thrust_vector/README.md); lo script
`build_tvc.py` si lancia con `blender --python build_tvc.py`.

Le istruzioni qui sotto sono quelle originali dei pezzi.

---

## Porta-pinne (`porta_pinne/`)

Manicotto che si infila sulla bottiglia con **3 pinne trapezoidali** già
allineate a 120°. Lo crea uno script per **Autodesk Fusion**, che salva anche l'STL.

**Eseguirlo**
1. In Fusion: *Utilità → Componenti aggiuntivi → Scripts e componenti aggiuntivi*.
2. Clicca **+** accanto a *I miei script* e scegli la cartella `porta_pinne`.
3. Seleziona `porta_pinne` → **Esegui**.
4. Si apre un nuovo disegno con il pezzo; l'STL viene salvato in
   `porta_pinne/porta_pinne.stl`.

**Cambiare le misure:** apri `porta_pinne.py` (anche con il Blocco note), modifica
i valori in cima al file e riesegui lo script.

| Valore | Predefinito | Cosa misurare |
|---|---|---|
| `CIRCONFERENZA_INTERNA` | 280 mm | circonferenza del foro del manicotto (foro da 89,13 mm), per la cola Conad da 1,5 L |
| `SPESSORE_MANICOTTO` | 1,2 mm | spessore della parete |
| `ALTEZZA_MANICOTTO` | 50 mm | lunghezza del tratto cilindrico disponibile vicino al collo |
| `RADICE` / `PUNTA` / `ALTEZZA_PINNA` | 110 / 50 / 80 mm | forma delle pinne |
| `SPESSORE_PINNA` | 2 mm | spessore delle pinne |
| `N_PINNE` | 3 | 3 o 4 |

**Montaggio:** il bordo inferiore del manicotto va dove la bottiglia inizia a
restringersi verso il collo. Le pinne sporgono oltre, verso l'ugello, e non
toccano la bottiglia. Fissalo con nastro o colla e controlla la stabilità con la
prova dello spago.

**Stampa:** PETG o ASA, non PLA (al sole si deforma). Il manicotto va stampato in
piedi, con le pinne verticali.

## Porta-pinne modulare (`porta_pinne_modulare/`) — consigliato

Stesso manicotto (foro con circonferenza interna 280 mm), ma le **pinne sono
separate e sostituibili**: se una si rompe, si ristampa solo quella.

- Il manicotto ha 3 **guide a T**. Ogni pinna ha alla radice una **linguetta**
  che entra nel canale della guida.
- La pinna si infila **dall'alto** e scorre fino al **fermo** in fondo alla guida:
  in volo la resistenza dell'aria la spinge contro il fermo.
- Un pezzo di **filamento da 1,75 mm** passato nel foro della guida (8 mm sotto
  il bordo superiore) blocca la pinna come una spina. Si toglie con le dita.

| File | Quanti | Come stamparlo | Peso PETG |
|---|---|---|---|
| `manicotto.stl` | 1 | in piedi, guide verticali | circa 29 g |
| `pinna.stl` | 3 + ricambi | sdraiata, con la faccia piatta sul piatto (la linguetta è a filo da quel lato: niente supporti) | circa 16 g l'una |

Giochi già previsti: lastra 2,0 mm in fessura da 2,4 mm, linguetta con 0,3 mm
per lato nel canale. Se la pinna entra troppo stretta o troppo larga, cambia
`GIOCO_FESSURA` e `GIOCO_LINGUETTA` nello script e riesegui.

## Sgancio del paracadute (`sgancio_paracadute/`)

Sostituisce i moduli A (ogiva) e B (giunto con il servo). **La squadretta del
servo aggancia direttamente l'ogiva**; una **molla stampata** la spinge fuori.

**Come funziona**
- Il servo sta **in piedi in un vano chiuso** contro la parete della baia: le
  alette appoggiano sul bordo del vano (due viti) e i fili scendono dentro il
  vano fino al foro nel fondo.
- Sotto la spalla dell'ogiva c'è un **dente a gancio** con una fessura curva.
  Con la squadretta **dentro la fessura** l'ogiva non può uscire (bloccata).
- La **molla è un pezzo unico stampato**: una corona appoggiata su tre
  colonnine della baia (con un perno ciascuna) e **tre lamine flessibili** lunghe
  35 mm. In punta a ogni lamina c'è un pattino, sotto i pioli dei tre appoggi
  dell'ogiva (a 60°, 190° e 300°). Con l'ogiva bloccata i pioli abbassano i
  pattini di 8 mm; liberata, le lamine si raddrizzano e la spingono fuori dritta.
- La squadretta si apre ruotando di circa **90° verso il centro della baia**:
  la molla spinge fuori l'ogiva, che si tira dietro il paracadute.
- Il **cordone del paracadute** va dall'**occhiello sul fondo** (parte fissa del
  razzo) al paracadute e all'ogiva: scende tutto insieme.
- **Tutta la baia, dal fondo alla spalla, è libera per il paracadute**, più la
  spalla e l'interno dell'ogiva cava.
- Dal lato opposto al servo c'è un **gancio passivo a cerniera**: un dente
  fisso nella parete della baia entra in una tasca della spalla dell'ogiva.
  Così l'ogiva è tenuta in **due punti opposti** (servo e gancio) e non si
  solleva da nessun lato. Quando il servo libera il suo lato, la molla alza
  quel lato e l'ogiva ruota sul gancio come un coperchio: dopo circa **11°** il
  gancio la lascia andare da solo. Il gancio fa anche da chiave (l'ogiva entra
  in un solo verso) e gli **smussi d'invito** la fanno entrare senza impuntarsi.

| File | Cosa | Come stamparlo | Peso PETG (pieno) |
|---|---|---|---|
| `baia.stl` | baia alta 72 mm, parete 1,6 mm: sotto un **manicotto con filettatura interna M80x6** che si avvita sul codolo filettato in cima al modulo C (come il modulo D), occhiello, vano del servo con passaggio e foro per i fili, tre colonnine con perno per la molla, dente fisso del gancio | in piedi sul manicotto; supporti solo sotto il fondo, dentro il manicotto (la filettatura si stampa da sola) | circa 82 g |
| `ogiva.stl` | ogiva cava alta 75 mm, spalla Ø 86,2 mm con smusso, dente a gancio, tre appoggi con piolo, tasca del gancio con rinforzo, traversina | in piedi sulla spalla, punta in alto | circa 52 g |
| `molla.stl` | molla stampata: corona, tre lamine da 1,8 mm, tre pattini | **piatta**, con i pattini verso l'alto: niente supporti. **PETG** (non PLA: si snerva e si rompe), riempimento 100 %, 3–4 perimetri | circa 4 g |

Totale circa **139 g** e **147 mm** (più i 10 mm del manicotto che coprono il codolo del modulo C) (prima versione: circa 260 g e 276 mm).

**Da comprare:** servo **9G tipo SG90** (Binghe, ingranaggi in plastica,
23 × 12 mm: entra nel vano). Nel kit controlla di usare un servo da **180°**,
non uno a rotazione continua (360°). Cordone in nylon o kevlar (1–2 m).
Le molle non si comprano più.

**La molla stampata:** in tutto spinge con circa 9 N (circa 3 N per lamina) per
8 mm: l'ogiva parte a circa 1 m/s. Non lasciarla compressa per ore: il PETG si
"siede" e perde forza. Chiudi l'ogiva poco prima del lancio e, se dopo tante
chiusure i pattini restano bassi, ristampala (4 g, pochi minuti). Il servo non
deve vincere la molla: la spinta va sull'albero, non contro la rotazione.

**Montaggio**
1. Servo nel vano (albero verso l'alto), alette sul bordo con due viti; i fili
   escono dall'apertura sul lato corto del vano (lato lontano dall'albero, dove esce
   il cavo dell'SG90) e scendono nell'asola del fondo (8 × 13 mm, ci passa anche il
   connettore), dentro
   il codolo del modulo C.
   La baia si avvita sul modulo C (filetto destro, senso orario guardando
   dall'alto) fino a battuta: è la stessa filettatura che usa il modulo D.
   Poi si allinea il foro da 2,5 mm sul manicotto (lato del gancio) con quello
   del codolo e si mette la vite, come tra i moduli C e D: la testa entra nella
   sede Ø 6 mm profonda 4 mm, a filo con l'esterno.
2. Squadretta a un braccio, **accorciata a 16 mm** dall'albero: a
   `OGIVA_BLOCCATA` sta nella fessura del dente, a `OGIVA_LIBERA` è ruotata di
   90° verso il centro.
3. Molla stampata sulle tre colonnine, con i perni nei fori e i pattini verso
   l'alto.
4. Cordone: occhiello del fondo → paracadute → traversina dell'ogiva;
   paracadute ripiegato sul fondo della baia.
5. Squadretta in posizione libera. Si tiene l'ogiva inclinata, si infila prima
   la tasca sul dente fisso (lato opposto al servo), poi si abbassa il lato del
   servo come un coperchio, piegando le lamine, e si chiude.

**Prova sul banco (prima di ogni volo):** chiudi e apri più volte: l'ogiva deve
restare ferma se la tiri da bloccata, e saltare fuori da sola quando si sblocca.

Verifiche fatte in Fusion: nessuna compenetrazione; niente oltre i 90 mm;
squadretta bloccata = ogiva trattenuta, ruotata di 30–120° = ogiva libera; corsa
completa senza toccare dente o baia; ogiva chiusa che prova ad alzarsi (dritta
o dal lato del gancio) = trattenuta; apertura sulla cerniera da 0,5° a 30° senza
urti con baia, servo o squadretta aperta; il gancio la libera da circa 11°; servo nel vano senza contatti; molla stampata in un pezzo
solo, senza toccare baia, servo o squadretta; i pioli dell'ogiva bloccata
premono i pattini di 8 mm e li lasciano dopo 8 mm di corsa; sotto le lamine
c'è spazio per piegarsi.

Lo script disegna solo i pezzi da stampare. Con `INGOMBRO_SERVO = True` in
cima al file disegna anche servo e squadretta come riferimento.

## Anelli di prova (`anelli_prova/`)

Cinque anelli alti 6 mm con foro da 88,6 a 91,4 mm (le tacche sull'esterno
dicono il numero). Si stampano in pochi minuti: servono a verificare quale
foro scorre meglio sulla bottiglia prima di stampare il porta-pinne intero.
