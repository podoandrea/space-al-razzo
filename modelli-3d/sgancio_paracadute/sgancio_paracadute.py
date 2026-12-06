"""
sgancio_paracadute.py - script per Autodesk Fusion
--------------------------------------------------
Sgancio del paracadute compatto: la squadretta del servo aggancia
direttamente l'ogiva.

- Il servo sta in un VANO chiuso contro la parete della baia: le alette
  appoggiano sul bordo del vano (due viti), i fili scendono dentro il vano
  fino al foro nel fondo. Il paracadute non tocca il servo.
- Sotto la spalla dell'ogiva c'e' un DENTE a gancio con una fessura curva:
  con la squadretta dentro la fessura l'ogiva e' bloccata.
- La squadretta si apre ruotando di ~90 gradi verso il centro della baia:
  la MOLLA STAMPATA (un pezzo unico: corona con tre lamine flessibili)
  spinge l'ogiva sui tre pioli sotto la spalla. L'ogiva si tira dietro il
  paracadute con il cordone.
- Dal lato opposto al servo c'e' un GANCIO PASSIVO a cerniera: un dente
  fisso nella parete della baia entra in una tasca della spalla. L'ogiva e'
  tenuta in due punti opposti (servo e gancio) e non si solleva da nessun
  lato. Si chiude agganciando prima il gancio e abbassando l'ogiva come un
  coperchio; quando il servo libera il suo lato, la molla la fa ruotare
  attorno al gancio, che si sfila da solo. Il gancio fa anche da chiave.
- La tasca e gli scarichi dal lato del servo non sono disegnati a mano:
  l'ogiva viene "scavata" togliendo tutto cio' che toccherebbe la baia
  mentre ruota attorno alla cerniera (asse sul bordo esterno, lato gancio).
- Smussi d'invito sul bordo della baia e sulla spalla.
- Il paracadute e' legato all'occhiello sul fondo (parte fissa del razzo) e
  all'ogiva: scende tutto insieme. Ha per se' tutta la baia, dal fondo alla
  spalla, piu' la spalla e l'interno dell'ogiva cava.

Pezzi (asse Z = asse del razzo, punta verso +Z, misure in mm):
  Baia       al posto dei moduli A e B; sotto ha un manicotto con
             filettatura interna M80x6 (come il modulo D) che si avvita sul
             codolo filettato in cima al modulo C
  Ogiva      cava, spalla con dente di blocco, tre appoggi con piolo,
             tasca della cerniera e traversina per il cordone
  Molla      corona appoggiata su tre colonnine della baia, con tre lamine
             a sbalzo che finiscono con un pattino sotto i pioli dell'ogiva.
             Si stampa piatta, senza supporti, in PETG
Il servo (9G tipo SG90, ingranaggi in plastica, 23 x 12 mm) non fa parte
del modello: la baia ha il suo vano. Con INGOMBRO_SERVO = True si
disegnano servo e squadretta come riferimento (per le verifiche).

Esporta gli STL di baia, ogiva e molla nella cartella dello script.
"""

import math
import os

import adsk.core
import adsk.fusion

# ---------------------------------------------------------------------
# MISURE (mm)
# ---------------------------------------------------------------------
D_ESTERNO = 90.0          # diametro del razzo
PARETE = 1.6              # parete della baia
ALTEZZA_BAIA = 60.0       # dal fondo al bordo superiore (minimo ~42: il servo deve starci)

# manicotto filettato che si avvita sul modulo C (codolo M80x6 alto 10 mm)
FILETTO = ("ISO Metric profile", "M80x6", "6H")   # uguale alla femmina del modulo D
FILETTO_D_MINORE = 73.9   # foro prima della filettatura
INNESTO_ALTEZZA = 10.0    # = altezza del codolo del modulo C
SCARICO_D = 80.8          # sotto il fondo: 0,5 mm di gioco sopra la cima del codolo
SCARICO_ALTEZZA = 0.5
# fili del servo: escono dalla faccia corta lontana dall'albero (lato +Y), passano
# da un'apertura nella parete corta del vano e scendono in un'asola del fondo
FORO_FILI = (15.5, 15.5)  # centro dell'asola, dentro il foro da 60 mm del codolo del modulo C
ASOLA_FILI = (8.0, 13.0)  # larga x lunga: ci passa il connettore del servo (~7,6 x 2,5)
ASOLA_ANGOLO = 135.0      # direzione del lato lungo dell'asola
APERTURA_VANO = (8.2, 9.0)  # apertura nella parete corta del vano: larga x alta
# foro per la spina che blocca la baia sul modulo C (uguale a quello tra C e D):
# radiale, a 180 gradi, a meta' filettatura, allineato al foro del codolo
FORO_SPINA_D = 2.5
FORO_SPINA_Z = 5.01
SEDE_VITE_D = 6.0         # sede per la testa della vite, come nel modulo D
SEDE_VITE_PROFONDITA = 4.0
FONDO = 2.0
GIOCO = 0.3               # gioco per lato tra pezzi che scorrono
SMUSSO = 0.8              # smussi d'invito

# servo 9G (Binghe, tipo SG90) in piedi, lato lungo tangente alla parete
INGOMBRO_SERVO = False    # True: disegna servo e squadretta come riferimento
SERVO_LARGHEZZA = 12.2
SERVO_LUNGHEZZA = 22.8
SERVO_ALTEZZA = 22.7
SERVO_ALBERO_DAL_BORDO = 5.9
SERVO_ALETTE_ALTEZZA = 15.9   # dal fondo del servo al lato inferiore delle alette
SERVO_ALETTE_LUNGHEZZA = 32.2
SERVO_INTERASSE_VITI = 27.6
GIOCO_SERVO = 0.3
VANO_PARETE = 1.6
D_VITE = 1.8
SQUADRETTA_SOPRA_SERVO = 4.0  # altezza della squadretta sopra il corpo del servo
SQUADRETTA_RAGGIO = 15.0      # distanza albero - centro del dente
SQUADRETTA_PUNTA = 16.0       # distanza albero - punta della squadretta (accorciala a questa misura)
SQUADRETTA_ANGOLO = 68.0      # direzione della squadretta "bloccata" (si apre verso il centro)
SQUADRETTA_LARGHEZZA = 4.0

# ogiva
OGIVA_ALTEZZA = 75.0       # piu' corta: 105 -> 75 mm (L/D ~0,85, va bene alle velocita' di un razzo ad acqua)
OGIVA_PARETE = 2.0
OGIVA_PUNTA_PIENA = 6.0
OGIVA_FONDO = 2.0
SPALLA_ALTEZZA = 10.0
SPALLA_PARETE = 1.6
DENTE_ALTEZZA = 7.0       # quanto scende il dente sotto la spalla
FESSURA = 2.6             # altezza della fessura per la squadretta (squadretta ~1,5 mm)
TRAVERSINA = 6.0
D_FORO_TRAVERSINA = 4.0

# gancio passivo a cerniera (dal lato opposto al servo, a 180 gradi)
GANCIO_LARGHEZZA = 8.0    # dente fisso nella baia, largo
GANCIO_SPORGENZA = 2.0    # quanto entra nella spalla
GANCIO_ALTEZZA = 2.0      # parte dritta del dente (sotto c'e' un cuneo a 45 gradi)
GANCIO_GIOCO = 0.25       # gioco attorno al dente nella tasca
RINFORZO_SPESSORE = 3.6   # la spalla e' piu' spessa attorno alla tasca
RINFORZO_GRADI = 12.0     # mezza larghezza del rinforzo
CERNIERA_GRADI = 28       # rotazione simulata per scavare l'ogiva (oltre si sfila)

# molla stampata: corona + tre lamine a sbalzo (PETG)
MOLLE_ANGOLI = (60.0, 190.0, 300.0)   # pattini sotto i pioli dell'ogiva
MOLLE_RAGGIO = 37.0       # distanza dei pioli dall'asse del razzo
RADICI = (115.0, 135.0, 245.0)        # dove ogni lamina si attacca alla corona
CORONA_ANGOLI = (50.0, 310.0)         # la corona gira dal lato opposto al servo
CORONA_R_INT = 40.0
LAMA_R = (33.5, 39.0)     # lamine: larghe 5,5 mm
LAMA_SPESSORE = 1.8
CORSA_MOLLA = 8.0         # di quanto si abbassa il pattino quando l'ogiva e' bloccata
PATTINO_D = 6.0
LINGUETTA = 6.0           # mezza larghezza (gradi) delle linguette di attacco
PERNO_R = 38.5            # perni e fori della molla dentro la linguetta (~2,5 mm di materiale attorno)
PERNO_D = 2.5             # perni delle colonnine nei fori della molla
PERNO_ALTEZZA = 1.6
APPOGGIO_ALTEZZA = 4.0    # appoggio sotto la spalla dell'ogiva
PIOLO_D = 5.0             # piolo che preme sul pattino
PIOLO_LUNGHEZZA = 3.0

OCCHIELLO_X = -18.0       # occhiello di ancoraggio del paracadute sul fondo
D_FORO_OCCHIELLO = 4.0
D_FORO_FILI = 6.0

CARTELLA = os.path.dirname(os.path.abspath(__file__))


def cm(mm):
    return mm / 10.0


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    estr = root.features.extrudeFeatures
    giri = root.features.revolveFeatures
    VI = adsk.core.ValueInput
    NUOVO = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    UNISCI = adsk.fusion.FeatureOperations.JoinFeatureOperation
    TAGLIA = adsk.fusion.FeatureOperations.CutFeatureOperation

    R = D_ESTERNO / 2
    r_int = R - PARETE

    z_fondo = INNESTO_ALTEZZA
    z_dentro = z_fondo + FONDO
    z_cima = z_dentro + ALTEZZA_BAIA
    z_spalla = z_cima - SPALLA_ALTEZZA
    z_dente = z_spalla - DENTE_ALTEZZA
    # squadretta subito sotto la spalla, nel mezzo della fessura del dente
    z_squadretta = z_dente + 2.0 + FESSURA / 2
    z_servo_sopra = z_squadretta - SQUADRETTA_SOPRA_SERVO
    z_servo_sotto = z_servo_sopra - SERVO_ALTEZZA
    z_alette = z_servo_sotto + SERVO_ALETTE_ALTEZZA

    # servo: lato lungo lungo Y, il piu' vicino possibile alla parete (asse +X)
    x_servo_est = math.sqrt((r_int - 0.4) ** 2 - (SERVO_ALETTE_LUNGHEZZA / 2) ** 2)
    x_servo_int = x_servo_est - SERVO_LARGHEZZA
    y_servo = (-SERVO_LUNGHEZZA / 2, SERVO_LUNGHEZZA / 2)
    albero = ((x_servo_int + x_servo_est) / 2, y_servo[0] + SERVO_ALBERO_DAL_BORDO)
    y_viti = (-SERVO_INTERASSE_VITI / 2, SERVO_INTERASSE_VITI / 2)

    # ---- aiuti ---------------------------------------------------------
    piani = {}

    def piano(z):
        if abs(z) < 1e-9:
            return root.xYConstructionPlane
        chiave = round(z, 4)
        if chiave not in piani:
            inp = root.constructionPlanes.createInput()
            inp.setByOffset(root.xYConstructionPlane, VI.createByReal(cm(z)))
            piani[chiave] = root.constructionPlanes.add(inp)
        return piani[chiave]

    def schizzo(z, nome):
        sk = root.sketches.add(piano(z))
        sk.name = nome
        return sk

    def punto(sk, x, y, z):
        return sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z)))

    def cerchio(sk, z, x, y, r):
        sk.sketchCurves.sketchCircles.addByCenterRadius(punto(sk, x, y, z), cm(r))

    def poligono(sk, z, vertici):
        pts = [punto(sk, x, y, z) for x, y in vertici]
        for i in range(len(pts)):
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % len(pts)])

    def rettangolo(sk, z, x1, y1, x2, y2):
        poligono(sk, z, ((x1, y1), (x2, y1), (x2, y2), (x1, y2)))

    def tutti(sk):
        c = adsk.core.ObjectCollection.create()
        for p in sk.profiles:
            c.add(p)
        return c

    def piu_anelli(sk):
        return max(sk.profiles, key=lambda p: p.profileLoops.count)

    def estrudi(profili, op, h, corpi=None, simmetrico=False):
        inp = estr.createInput(profili, op)
        if simmetrico:
            inp.setSymmetricExtent(VI.createByReal(cm(h)), True)
        else:
            inp.setDistanceExtent(False, VI.createByReal(cm(h)))
        if corpi:
            inp.participantBodies = corpi
        return estr.add(inp)

    def anello(z, r1, r2, h, op, corpi=None, nome="Anello"):
        sk = schizzo(z, nome)
        cerchio(sk, z, 0, 0, r1)
        cerchio(sk, z, 0, 0, r2)
        return estrudi(piu_anelli(sk), op, h, corpi)

    def rivoluzione(vertici, op, corpi, nome):
        """Profilo chiuso (r, z) nel piano XZ fatto girare attorno all'asse Z."""
        sk = root.sketches.add(root.xZConstructionPlane)
        sk.name = nome
        pts = [punto(sk, r, 0, z) for r, z in vertici]
        for i in range(len(pts)):
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % len(pts)])
        inp = giri.createInput(sk.profiles.item(0), root.zConstructionAxis, op)
        inp.setAngleExtent(False, VI.createByString("360 deg"))
        if corpi:
            inp.participantBodies = corpi
        return giri.add(inp)

    def ogiva_rivoluzione(R_o, L_o, z0, op, corpi, nome):
        """Ogiva tangente di raggio R_o e altezza L_o con la base a z0."""
        rho = (R_o * R_o + L_o * L_o) / (2 * R_o)
        sk = root.sketches.add(root.xZConstructionPlane)
        sk.name = nome
        pts = adsk.core.ObjectCollection.create()
        n = 24
        for i in range(n + 1):
            x = L_o * i / n  # dalla base: r = R_o alla base, 0 in punta
            r = math.sqrt(max(0.0, rho * rho - x * x)) + R_o - rho
            pts.add(punto(sk, max(r, 0.0), 0, z0 + x))
        curva = sk.sketchCurves.sketchFittedSplines.add(pts)
        linee = sk.sketchCurves.sketchLines
        base = linee.addByTwoPoints(punto(sk, 0, 0, z0), curva.startSketchPoint)
        linee.addByTwoPoints(curva.endSketchPoint, base.startSketchPoint)
        inp = giri.createInput(sk.profiles.item(0), root.zConstructionAxis, op)
        inp.setAngleExtent(False, VI.createByString("360 deg"))
        if corpi:
            inp.participantBodies = corpi
        return giri.add(inp)

    # ---- BAIA ------------------------------------------------------------
    baia = anello(0, FILETTO_D_MINORE / 2, R, INNESTO_ALTEZZA, NUOVO,
                  nome="Manicotto filettato").bodies.item(0)
    baia.name = "Baia"
    filetti = root.features.threadFeatures
    faccia = [f for f in baia.faces if isinstance(f.geometry, adsk.core.Cylinder)
              and abs(f.geometry.radius - cm(FILETTO_D_MINORE / 2)) < 1e-4][0]
    facce = adsk.core.ObjectCollection.create()
    facce.add(faccia)
    inp = filetti.createInput(facce, filetti.createThreadInfo(True, *FILETTO))
    inp.isFullLength = True
    inp.isModeled = True
    filetti.add(inp).name = "Filettatura M80x6"
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "Foro spina"
    sk.sketchCurves.sketchCircles.addByCenterRadius(punto(sk, 0, 0, FORO_SPINA_Z), cm(FORO_SPINA_D / 2))
    inp = estr.createInput(sk.profiles.item(0), TAGLIA)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(cm(-R - 2)))
    inp.setDistanceExtent(False, VI.createByReal(cm(R + 2 - FILETTO_D_MINORE / 2 + 1)))
    inp.participantBodies = [baia]
    estr.add(inp)
    sk = root.sketches.add(root.yZConstructionPlane)
    sk.name = "Sede testa vite"
    sk.sketchCurves.sketchCircles.addByCenterRadius(punto(sk, 0, 0, FORO_SPINA_Z), cm(SEDE_VITE_D / 2))
    inp = estr.createInput(sk.profiles.item(0), TAGLIA)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByReal(cm(-R - 2)))
    inp.setDistanceExtent(False, VI.createByReal(cm(2 + SEDE_VITE_PROFONDITA)))
    inp.participantBodies = [baia]
    estr.add(inp)
    # fondo con il foro per i fili (dentro il vano del servo)
    x_fili, y_fili = FORO_FILI
    sk = schizzo(z_fondo, "Fondo")
    cerchio(sk, z_fondo, 0, 0, R)
    r_as, h_as = ASOLA_FILI[0] / 2, ASOLA_FILI[1] / 2 - ASOLA_FILI[0] / 2
    ux, uy = math.cos(math.radians(ASOLA_ANGOLO)), math.sin(math.radians(ASOLA_ANGOLO))
    a1 = sk.sketchCurves.sketchArcs.addByCenterStartSweep(
        punto(sk, x_fili + ux * h_as, y_fili + uy * h_as, z_fondo),
        punto(sk, x_fili + ux * h_as + uy * r_as, y_fili + uy * h_as - ux * r_as, z_fondo), math.pi)
    a2 = sk.sketchCurves.sketchArcs.addByCenterStartSweep(
        punto(sk, x_fili - ux * h_as, y_fili - uy * h_as, z_fondo),
        punto(sk, x_fili - ux * h_as - uy * r_as, y_fili - uy * h_as + ux * r_as, z_fondo), math.pi)
    sk.sketchCurves.sketchLines.addByTwoPoints(a1.endSketchPoint, a2.startSketchPoint)
    sk.sketchCurves.sketchLines.addByTwoPoints(a2.endSketchPoint, a1.startSketchPoint)
    estrudi(piu_anelli(sk), UNISCI, FONDO, [baia])
    sk = schizzo(z_fondo, "Scarico sopra il codolo")
    cerchio(sk, z_fondo, 0, 0, SCARICO_D / 2)
    estrudi(sk.profiles.item(0), TAGLIA, SCARICO_ALTEZZA, [baia])
    anello(z_dentro, r_int, R, z_cima - z_dentro, UNISCI, [baia], "Tubo")

    # occhiello per il cordone del paracadute
    sk = schizzo(z_dentro, "Occhiello")
    rettangolo(sk, z_dentro, OCCHIELLO_X - 4, -3, OCCHIELLO_X + 4, 3)
    estrudi(sk.profiles.item(0), UNISCI, 9, [baia])
    sk = root.sketches.add(root.xZConstructionPlane)
    sk.name = "Foro occhiello"
    sk.sketchCurves.sketchCircles.addByCenterRadius(
        punto(sk, OCCHIELLO_X, 0, z_dentro + 5), cm(D_FORO_OCCHIELLO / 2))
    estrudi(sk.profiles.item(0), TAGLIA, 10, [baia], simmetrico=True)

    # vano del servo: pareti dal fondo fino alle alette, saldato alla parete
    g = GIOCO_SERVO
    vano_x_int = x_servo_int - g - VANO_PARETE
    vano_y = SERVO_ALETTE_LUNGHEZZA / 2 + 0.8
    sk = schizzo(z_dentro, "Vano servo")
    rettangolo(sk, z_dentro, vano_x_int, -vano_y, r_int + 1.0, vano_y)
    estrudi(sk.profiles.item(0), UNISCI, z_alette - z_dentro, [baia])
    sk = schizzo(z_dentro, "Interno vano servo")
    rettangolo(sk, z_dentro, x_servo_int - g, y_servo[0] - g, x_servo_est + g, y_servo[1] + g)
    estrudi(sk.profiles.item(0), TAGLIA, z_alette - z_dentro + 1, [baia])
    # passaggio dei fili nella parete corta del vano (lato +Y), sul fondo
    sk = schizzo(z_dentro, "Passaggio fili vano")
    x_c = (x_servo_int + x_servo_est) / 2
    rettangolo(sk, z_dentro, x_c - APERTURA_VANO[0] / 2, y_servo[1] + g - 0.7,
               x_c + APERTURA_VANO[0] / 2, vano_y + 0.7)
    estrudi(sk.profiles.item(0), TAGLIA, APERTURA_VANO[1], [baia])
    sk = schizzo(z_alette - 8, "Fori viti servo")
    for y_v in y_viti:
        cerchio(sk, z_alette - 8, albero[0], y_v, D_VITE / 2)
    estrudi(tutti(sk), TAGLIA, 8, [baia])

    # molla stampata: quote. Con l'ogiva bloccata il piolo preme il pattino
    # fino a z_pattino; libera, la lamina si raddrizza e il pattino sale di
    # CORSA_MOLLA spingendo fuori l'ogiva.
    z_appoggio = z_spalla - APPOGGIO_ALTEZZA
    z_pattino = z_appoggio - PIOLO_LUNGHEZZA
    z_lama_sopra = z_appoggio - 1.0
    z_lama_sotto = z_lama_sopra - LAMA_SPESSORE
    pattino_h = z_pattino + CORSA_MOLLA - z_lama_sopra
    r_lama = (LAMA_R[0] + LAMA_R[1]) / 2
    r_corona = r_int - GIOCO

    def ruota(r, a_gradi, t=0.0):
        a = math.radians(a_gradi)
        return (r * math.cos(a) - t * math.sin(a), r * math.sin(a) + t * math.cos(a))

    def settore(sk, z, r1, r2, a1, a2):
        """Corona circolare da a1 ad a2 gradi (a2 > a1)."""
        c = punto(sk, 0, 0, z)
        archi = sk.sketchCurves.sketchArcs
        linee = sk.sketchCurves.sketchLines
        giro = math.radians(a2 - a1)
        x2, y2 = ruota(r2, a1)
        x1, y1 = ruota(r1, a1)
        e = archi.addByCenterStartSweep(c, punto(sk, x2, y2, z), giro)
        i = archi.addByCenterStartSweep(c, punto(sk, x1, y1, z), giro)
        linee.addByTwoPoints(i.startSketchPoint, e.startSketchPoint)
        linee.addByTwoPoints(i.endSketchPoint, e.endSketchPoint)

    def cuneo(a, r_da, z_sotto, larghezza, nome):
        """Cuneo a 45 gradi sotto una mensola attaccata alla parete."""
        pin = root.constructionPlanes.createInput()
        pin.setByAngle(root.zConstructionAxis, VI.createByString(f"{a} deg"), root.xZConstructionPlane)
        pr = root.constructionPlanes.add(pin)
        sk = root.sketches.add(pr)
        sk.name = nome
        h = r_int + 1.0 - r_da
        tri = [(r_da, z_sotto), (r_int + 1.0, z_sotto), (r_int + 1.0, z_sotto - h)]
        pts = []
        for r, z in tri:
            x, y = ruota(r, a)
            pts.append(sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z))))
        for i in range(3):
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % 3])
        estrudi(sk.profiles.item(0), UNISCI, larghezza, [baia], simmetrico=True)

    # colonnine (sotto le linguette della molla) con un perno di centraggio
    r_perno = PERNO_R
    z_colonna = z_lama_sotto - 6.0
    for a in RADICI:
        sk = schizzo(z_colonna, f"Colonnina molla {a:.0f}")
        poligono(sk, z_colonna, [ruota(r_lama, a, -3.0), ruota(r_int + 1.0, a, -3.0),
                                 ruota(r_int + 1.0, a, 3.0), ruota(r_lama, a, 3.0)])
        estrudi(sk.profiles.item(0), UNISCI, z_lama_sotto - z_colonna, [baia])
        cuneo(a, r_lama, z_colonna, 6.0, f"Cuneo colonnina {a:.0f}")
        sk = schizzo(z_lama_sotto, f"Perno molla {a:.0f}")
        x, y = ruota(r_perno, a)
        cerchio(sk, z_lama_sotto, x, y, PERNO_D / 2)
        estrudi(sk.profiles.item(0), UNISCI, PERNO_ALTEZZA, [baia])

    # gancio passivo: dente fisso nella parete a 180 gradi, con un cuneo a 45
    # gradi sotto (si stampa senza supporti)
    def profilo_radiale(a, rz, larghezza, op, corpi, nome):
        pin = root.constructionPlanes.createInput()
        pin.setByAngle(root.zConstructionAxis, VI.createByString(f"{a} deg"), root.xZConstructionPlane)
        pr = root.constructionPlanes.add(pin)
        sk = root.sketches.add(pr)
        sk.name = nome
        pts = []
        for r, z in rz:
            x, y = ruota(r, a)
            pts.append(sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y), cm(z))))
        for i in range(len(pts)):
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % len(pts)])
        return estrudi(sk.profiles.item(0), op, larghezza, corpi, simmetrico=True)

    z_gancio_sopra = z_spalla + 5.5
    z_gancio_sotto = z_gancio_sopra - GANCIO_ALTEZZA
    r_gancio = r_int - GANCIO_SPORGENZA
    cuneo_h = GANCIO_SPORGENZA + 1.0
    profilo_radiale(180.0, [(r_int + 1.0, z_gancio_sotto - cuneo_h), (r_gancio, z_gancio_sotto),
                            (r_gancio, z_gancio_sopra), (r_int + 1.0, z_gancio_sopra)],
                    GANCIO_LARGHEZZA, UNISCI, [baia], "Gancio fisso")
    # sagoma del dente con il gioco: serve solo a scavare la tasca nell'ogiva
    g = GANCIO_GIOCO
    sagoma = profilo_radiale(180.0, [(r_int + 1.0, z_gancio_sotto - cuneo_h - g), (r_gancio - g, z_gancio_sotto - g * 0.4),
                                     (r_gancio - g, z_gancio_sopra + g), (r_int + 1.0, z_gancio_sopra + g)],
                             GANCIO_LARGHEZZA + 2 * g, NUOVO, None, "Sagoma gancio").bodies.item(0)

    # tutto cio' che va oltre il diametro esterno si rifila
    anello(0, R, R + 15, z_cima, TAGLIA, [baia], "Rifilo esterno baia")
    # smusso d'invito sul bordo interno superiore
    rivoluzione(((r_int - 0.01, z_cima - SMUSSO), (r_int + SMUSSO, z_cima + 0.01),
                 (r_int - 0.01, z_cima + 0.01)), TAGLIA, [baia], "Smusso bordo baia")

    # ---- OGIVA -----------------------------------------------------------
    r_spalla = r_int - GIOCO
    r_spalla_int = r_spalla - SPALLA_PARETE
    # la spalla entra 1 mm nella punta: cosi' le due parti si uniscono
    ogiva = anello(z_spalla, r_spalla_int, r_spalla, SPALLA_ALTEZZA + 1, NUOVO,
                   nome="Spalla ogiva").bodies.item(0)
    ogiva.name = "Ogiva"
    # traversina per il cordone (lungo Y, lontana dal servo e dal gancio)
    sk = schizzo(z_spalla, "Traversina")
    lim = r_spalla - SPALLA_PARETE / 2
    rettangolo(sk, z_spalla, -TRAVERSINA / 2, -lim, TRAVERSINA / 2, lim)
    cerchio(sk, z_spalla, 0, 0, D_FORO_TRAVERSINA / 2)
    estrudi(piu_anelli(sk), UNISCI, 4, [ogiva])

    # dente di blocco a GANCIO contro la parete della spalla. La fessura e'
    # una corona attorno all'albero che finisce appena oltre la punta della
    # squadretta: oltre la punta il dente resta intero e tiene unita la parte
    # sotto la squadretta, quella che trattiene l'ogiva.
    ang_dente = math.radians(SQUADRETTA_ANGOLO - 8)
    dente_c = (albero[0] + SQUADRETTA_RAGGIO * math.cos(ang_dente),
               albero[1] + SQUADRETTA_RAGGIO * math.sin(ang_dente))
    sk = schizzo(z_dente, "Dente")
    d = 5.0
    rettangolo(sk, z_dente, dente_c[0] - d, dente_c[1] - d, dente_c[0] + d, dente_c[1] + d)
    estrudi(sk.profiles.item(0), UNISCI, z_cima - z_dente, [ogiva])
    z_fes = z_squadretta - FESSURA / 2
    sk = schizzo(z_fes, "Fessura squadretta")
    a1, a2 = SQUADRETTA_ANGOLO - 40, SQUADRETTA_ANGOLO + 60
    r1, r2 = 1.0, SQUADRETTA_PUNTA + 1.0

    def sul_cerchio(r, a):
        a = math.radians(a)
        return punto(sk, albero[0] + r * math.cos(a), albero[1] + r * math.sin(a), z_fes)

    archi = sk.sketchCurves.sketchArcs
    linee = sk.sketchCurves.sketchLines
    interno = archi.addByThreePoints(sul_cerchio(r1, a1), sul_cerchio(r1, (a1 + a2) / 2), sul_cerchio(r1, a2))
    esterno = archi.addByThreePoints(sul_cerchio(r2, a1), sul_cerchio(r2, (a1 + a2) / 2), sul_cerchio(r2, a2))
    linee.addByTwoPoints(interno.startSketchPoint, esterno.startSketchPoint)
    linee.addByTwoPoints(interno.endSketchPoint, esterno.endSketchPoint)
    estrudi(sk.profiles.item(0), TAGLIA, FESSURA, [ogiva])

    # appoggi delle molline: blocchetti sotto la spalla con un piolo centrante
    for a in MOLLE_ANGOLI:
        cx, cy = ruota(MOLLE_RAGGIO, a)
        sk = schizzo(z_appoggio, f"Appoggio molla {a:.0f}")
        poligono(sk, z_appoggio, [ruota(MOLLE_RAGGIO - 6, a, -5), ruota(r_spalla + 1, a, -5),
                                  ruota(r_spalla + 1, a, 5), ruota(MOLLE_RAGGIO - 6, a, 5)])
        estrudi(sk.profiles.item(0), UNISCI, APPOGGIO_ALTEZZA + 1, [ogiva])
        z_p = z_appoggio - PIOLO_LUNGHEZZA
        sk = schizzo(z_p, f"Piolo molla {a:.0f}")
        cerchio(sk, z_p, cx, cy, PIOLO_D / 2)
        estrudi(sk.profiles.item(0), UNISCI, PIOLO_LUNGHEZZA + 0.5, [ogiva])

    # rinforzo della spalla attorno alla tasca del gancio: scende sotto la
    # spalla, cosi' sotto il dente fisso c'e' materiale che trattiene l'ogiva
    z_rinforzo = z_appoggio
    sk = schizzo(z_rinforzo, "Rinforzo cerniera")
    settore(sk, z_rinforzo, r_spalla - RINFORZO_SPESSORE, r_spalla, 180 - RINFORZO_GRADI, 180 + RINFORZO_GRADI)
    estrudi(sk.profiles.item(0), UNISCI, z_cima + 1 - z_rinforzo, [ogiva])

    # punta dell'ogiva (unita alla spalla) e cavita' interna
    L = OGIVA_ALTEZZA
    punta = ogiva_rivoluzione(R, L, z_cima, UNISCI, [ogiva], "Profilo ogiva")
    altri = [c for c in punta.bodies if c.name != ogiva.name]
    if altri:
        attrezzi = adsk.core.ObjectCollection.create()
        for c in altri:
            attrezzi.add(c)
        unisci = root.features.combineFeatures.createInput(ogiva, attrezzi)
        unisci.operation = UNISCI
        root.features.combineFeatures.add(unisci)
    ogiva_rivoluzione(R - OGIVA_PARETE, L - OGIVA_PUNTA_PIENA, z_cima + OGIVA_FONDO,
                      TAGLIA, [ogiva], "Interno ogiva")
    sk = schizzo(z_cima - 1, "Apertura ogiva")
    cerchio(sk, z_cima - 1, 0, 0, r_spalla_int)
    estrudi(sk.profiles.item(0), TAGLIA, OGIVA_FONDO + 2, [ogiva])
    # il dente non deve sporgere oltre la spalla (toccherebbe la parete della baia)
    anello(z_dente - 1, r_spalla, R + 15, z_cima - z_dente + 1, TAGLIA, [ogiva], "Rifilo spalla")
    # gli appoggi delle molle rifilati anche sul lato dell'asse non servono: restano dentro la spalla
    # smusso d'invito sul bordo inferiore della spalla
    rivoluzione(((r_spalla + 0.01, z_spalla - 0.01), (r_spalla - SMUSSO, z_spalla - 0.01),
                 (r_spalla + 0.01, z_spalla + SMUSSO)), TAGLIA, [ogiva], "Smusso spalla")

    # ---- CERNIERA: l'ogiva ruota attorno al bordo esterno della baia dal lato
    # del gancio (asse lungo Y in x = -R, z = z_cima). Si toglie dall'ogiva
    # tutto cio' che la baia (e il dente fisso con il suo gioco) toccherebbe
    # durante la rotazione: nascono cosi' la tasca e gli scarichi.
    tbm = adsk.fusion.TemporaryBRepManager.get()
    scatola = tbm.createBox(adsk.core.OrientedBoundingBox3D.create(
        adsk.core.Point3D.create(0, 0, cm(z_cima - 16)), adsk.core.Vector3D.create(1, 0, 0),
        adsk.core.Vector3D.create(0, 1, 0), cm(2 * R + 6), cm(2 * R + 6), cm(34)))
    vicino = tbm.copy(baia)
    tbm.booleanOperation(vicino, scatola, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    asse_p = adsk.core.Point3D.create(cm(-R), 0, cm(z_cima))
    asse_v = adsk.core.Vector3D.create(0, 1, 0)
    bf = root.features.baseFeatures.add()
    bf.startEdit()
    for k in range(0, 2 * CERNIERA_GRADI + 1):
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(k / 2), asse_v, asse_p)   # la baia vista dall'ogiva che si apre
        for sorgente in ((vicino, sagoma) if k else (sagoma,)):
            c = tbm.copy(sorgente)
            tbm.transform(c, m)
            root.bRepBodies.add(c, bf)
    bf.finishEdit()
    attrezzi = adsk.core.ObjectCollection.create()
    for i in range(bf.bodies.count):
        attrezzi.add(bf.bodies.item(i))
    scavo = root.features.combineFeatures.createInput(ogiva, attrezzi)
    scavo.operation = TAGLIA
    scavo.isKeepToolBodies = False
    root.features.combineFeatures.add(scavo)
    root.features.removeFeatures.add(sagoma)

    # ---- MOLLA STAMPATA ------------------------------------------------------
    sk = schizzo(z_lama_sotto, "Corona molla")
    settore(sk, z_lama_sotto, CORONA_R_INT, r_corona, *CORONA_ANGOLI)
    molla = estrudi(sk.profiles.item(0), NUOVO, LAMA_SPESSORE).bodies.item(0)
    molla.name = "Molla stampata"
    mezzo_pattino = math.degrees((PATTINO_D / 2 + 0.5) / r_lama)
    # prima le linguette (attaccate alla corona), poi le lamine che partono da li'
    for radice in RADICI:
        sk = schizzo(z_lama_sotto, f"Linguetta {radice:.0f}")
        settore(sk, z_lama_sotto, LAMA_R[0], r_corona, radice - LINGUETTA, radice + LINGUETTA)
        estrudi(sk.profiles.item(0), UNISCI, LAMA_SPESSORE, [molla])
    for punta, radice in zip(MOLLE_ANGOLI, RADICI):
        sk = schizzo(z_lama_sotto, f"Lamina {punta:.0f}")
        da, a = (punta - mezzo_pattino, radice) if radice > punta else (radice, punta + mezzo_pattino)
        settore(sk, z_lama_sotto, LAMA_R[0], LAMA_R[1], da, a)
        estrudi(sk.profiles.item(0), UNISCI, LAMA_SPESSORE, [molla])
        sk = schizzo(z_lama_sopra, f"Pattino {punta:.0f}")
        x, y = ruota(r_lama, punta)
        cerchio(sk, z_lama_sopra, x, y, PATTINO_D / 2)
        estrudi(sk.profiles.item(0), UNISCI, pattino_h, [molla])
        sk = schizzo(z_lama_sotto, f"Foro perno {radice:.0f}")
        x, y = ruota(r_perno, radice)
        cerchio(sk, z_lama_sotto, x, y, PERNO_D / 2 + 0.25)
        estrudi(sk.profiles.item(0), TAGLIA, LAMA_SPESSORE, [molla])

    # ---- INGOMBRO SERVO E SQUADRETTA (solo riferimento) -------------------
    if INGOMBRO_SERVO:
        sk = schizzo(z_servo_sotto, "Ingombro servo")
        rettangolo(sk, z_servo_sotto, x_servo_int, y_servo[0], x_servo_est, y_servo[1])
        servo = estrudi(sk.profiles.item(0), NUOVO, SERVO_ALTEZZA).bodies.item(0)
        servo.name = "Ingombro servo (non stampare)"
        sk = schizzo(z_alette, "Alette servo")
        rettangolo(sk, z_alette, x_servo_int, -SERVO_ALETTE_LUNGHEZZA / 2,
                   x_servo_est, SERVO_ALETTE_LUNGHEZZA / 2)
        estrudi(sk.profiles.item(0), UNISCI, 2.5, [servo])
        ang = math.radians(SQUADRETTA_ANGOLO)
        z_sq = z_squadretta - 0.75
        sk = schizzo(z_sq, "Squadretta")
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy * SQUADRETTA_LARGHEZZA / 2, ux * SQUADRETTA_LARGHEZZA / 2
        lun = SQUADRETTA_PUNTA
        poligono(sk, z_sq, ((albero[0] + px, albero[1] + py),
                            (albero[0] + ux * lun + px, albero[1] + uy * lun + py),
                            (albero[0] + ux * lun - px, albero[1] + uy * lun - py),
                            (albero[0] - px, albero[1] - py)))
        sq = estrudi(sk.profiles.item(0), NUOVO, 1.5).bodies.item(0)
        sq.name = "Squadretta bloccata (non stampare)"

    # ---- ESPORTAZIONE -----------------------------------------------------
    export = design.exportManager
    for corpo, nome in ((baia, "baia"), (ogiva, "ogiva"), (molla, "molla")):
        opz = export.createSTLExportOptions(corpo, os.path.join(CARTELLA, nome + ".stl"))
        opz.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        export.execute(opz)

    app.activeViewport.fit()
    print(f"Baia alta {z_cima:.0f} mm, ogiva {OGIVA_ALTEZZA:.0f} mm, totale {z_cima + OGIVA_ALTEZZA:.0f} mm")
    print(f"Albero del servo in ({albero[0]:.1f}, {albero[1]:.1f}), squadretta a z = {z_squadretta:.1f}")
    lun = math.radians(abs(RADICI[0] - MOLLE_ANGOLI[0])) * r_lama
    print(f"Molla: lamine z {z_lama_sotto:.1f}-{z_lama_sopra:.1f}, pattino libero fino a z {z_lama_sopra + pattino_h:.1f}, "
          f"bloccato a z {z_pattino:.1f}; lamina lunga {lun:.1f} mm")
    for corpo in (baia, ogiva, molla):
        print(f"  {corpo.name}: circa {corpo.volume * 1.27:.0f} g in PETG pieno")
