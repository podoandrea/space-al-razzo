"""
porta_pinne_modulare.py - script per Autodesk Fusion
----------------------------------------------------
Porta-pinne con pinne SOSTITUIBILI: se una pinna si rompe si cambia solo quella.

- Manicotto: si infila sulla bottiglia e ha N guide con un canale a "T".
- Pinna: lastra trapezoidale con una linguetta alla radice, a filo con una
  faccia della lastra (cosi' si stampa sdraiata senza supporti). Si infila nella
  guida DALL'ALTO e scorre fino al fermo in fondo: in volo la resistenza
  dell'aria la spinge contro il fermo.
- Spina: un pezzo di filamento da 1,75 mm passa nel foro della guida e della
  pinna e la blocca. Si toglie con le dita per cambiare la pinna.

Esporta due STL nella cartella dello script:
    manicotto.stl  -> stampalo in piedi (guide verticali)
    pinna.stl      -> stampane 3 (+ ricambi), sdraiate sul piatto

Orientamento: asse Z = asse del razzo, punta del razzo verso +Z. Il bordo
inferiore del manicotto (Z = 0) va dove la bottiglia inizia a restringersi
verso il collo.
"""

import math
import os

import adsk.core
import adsk.fusion

# ---------------------------------------------------------------------
# MISURE (mm)
# ---------------------------------------------------------------------
CIRCONFERENZA_INTERNA = 280.0  # foro del manicotto (cola Conad 1,5 L)
SPESSORE_MANICOTTO = 1.2
ALTEZZA_MANICOTTO = 50.0

N_PINNE = 3
RADICE = 110.0         # lato della pinna lungo il razzo
PUNTA = 50.0           # lato esterno
ALTEZZA_PINNA = 80.0   # sporgenza dal manicotto
FRECCIA = 50.0         # arretramento della punta rispetto alla radice
SPESSORE_PINNA = 2.0

# Guida a "T"
GUIDA_ALTEZZA = 6.0    # quanto sporge la guida dal manicotto
PARETE_GUIDA = 2.2     # spessore delle pareti ai lati del canale
CANALE_LARGO = 5.0     # parte larga del canale (per la linguetta)
CANALE_PROFONDO = 3.0
FONDO_CANALE = 0.8     # materiale tra manicotto e canale
FERMO = 4.0            # in fondo il canale e' chiuso per questi mm: la pinna si appoggia qui
GIOCO_FESSURA = 0.4    # fessura = spessore pinna + questo
GIOCO_LINGUETTA = 0.3  # gioco per lato della linguetta nel canale

# Spina di filamento
D_FORO_SPINA = 1.9
Z_SPINA_DAL_BORDO = 8.0  # distanza del foro dal bordo superiore

CARTELLA = os.path.dirname(os.path.abspath(__file__))
FILE_MANICOTTO = os.path.join(CARTELLA, "manicotto.stl")
FILE_PINNA = os.path.join(CARTELLA, "pinna.stl")


def cm(mm):
    return mm / 10.0


def rettangolo(schizzo, x1, x2, a1, a2, piano):
    """Rettangolo nello schizzo da coordinate del modello (mm).
    piano 'xy': (x, y) a z del piano; piano 'xz': (x, z) con y = 0."""
    if piano == "xy":
        pts = [(x1, a1), (x2, a1), (x2, a2), (x1, a2)]
        modello = [adsk.core.Point3D.create(cm(x), cm(a), 0) for x, a in pts]
    else:
        pts = [(x1, a1), (x2, a1), (x2, a2), (x1, a2)]
        modello = [adsk.core.Point3D.create(cm(x), 0, cm(a)) for x, a in pts]
    punti = [schizzo.modelToSketchSpace(p) for p in modello]
    linee = schizzo.sketchCurves.sketchLines
    for i in range(4):
        linee.addByTwoPoints(punti[i], punti[(i + 1) % 4])
    return schizzo.profiles.item(0)


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    estr = root.features.extrudeFeatures
    OP_NUOVO = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    OP_UNISCI = adsk.fusion.FeatureOperations.JoinFeatureOperation
    OP_TAGLIA = adsk.fusion.FeatureOperations.CutFeatureOperation

    r_int = CIRCONFERENZA_INTERNA / math.pi / 2
    r_est = r_int + SPESSORE_MANICOTTO
    H = ALTEZZA_MANICOTTO

    # Sezione trasversale (y = tangente). La lastra sta tra -s/2 e +s/2; la
    # linguetta parte dalla faccia -s/2 e va verso +y (a filo da un lato).
    largh_ling = CANALE_LARGO - 2 * GIOCO_LINGUETTA
    y_ling = (-SPESSORE_PINNA / 2, -SPESSORE_PINNA / 2 + largh_ling)
    y_canale = (y_ling[0] - GIOCO_LINGUETTA, y_ling[1] + GIOCO_LINGUETTA)
    y_guida = (y_canale[0] - PARETE_GUIDA, y_canale[1] + PARETE_GUIDA)

    def estrudi(profilo, op, distanza_mm, corpi=None, simmetrico=False):
        inp = estr.createInput(profilo, op)
        valore = adsk.core.ValueInput.createByReal(cm(distanza_mm))
        if simmetrico:
            inp.setSymmetricExtent(valore, True)
        else:
            inp.setDistanceExtent(False, valore)
        if corpi:
            inp.participantBodies = corpi
        return estr.add(inp)

    # ---- manicotto ------------------------------------------------------
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "Manicotto"
    c0 = adsk.core.Point3D.create(0, 0, 0)
    sk.sketchCurves.sketchCircles.addByCenterRadius(c0, cm(r_int))
    sk.sketchCurves.sketchCircles.addByCenterRadius(c0, cm(r_est))
    corona = next(p for p in sk.profiles if p.profileLoops.count == 2)
    manicotto = estrudi(corona, OP_NUOVO, H).bodies.item(0)
    manicotto.name = "Manicotto"

    # ---- una guida (a +X), poi ripetuta attorno all'asse ----------------
    funzioni = []
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "Guida"
    prof = rettangolo(sk, r_est - 0.5, r_est + GUIDA_ALTEZZA, y_guida[0], y_guida[1], "xy")
    funzioni.append(estrudi(prof, OP_UNISCI, H, [manicotto]))

    # fessura stretta per la lastra: per tutta l'altezza (la pinna passa anche dal fermo)
    r_fondo = r_est + FONDO_CANALE
    fessura = SPESSORE_PINNA + GIOCO_FESSURA
    sk = root.sketches.add(root.xYConstructionPlane)
    sk.name = "Fessura"
    prof = rettangolo(sk, r_fondo, r_est + GUIDA_ALTEZZA + 1, -fessura / 2, fessura / 2, "xy")
    funzioni.append(estrudi(prof, OP_TAGLIA, H, [manicotto]))

    # canale largo per la linguetta: da sopra il fermo fino al bordo superiore
    piani = root.constructionPlanes
    pin = piani.createInput()
    pin.setByOffset(root.xYConstructionPlane, adsk.core.ValueInput.createByReal(cm(FERMO)))
    piano_fermo = piani.add(pin)
    sk = root.sketches.add(piano_fermo)
    sk.name = "Canale"
    pts = [adsk.core.Point3D.create(cm(x), cm(y), cm(FERMO)) for x, y in (
        (r_fondo, y_canale[0]), (r_fondo + CANALE_PROFONDO, y_canale[0]),
        (r_fondo + CANALE_PROFONDO, y_canale[1]), (r_fondo, y_canale[1]))]
    pts = [sk.modelToSketchSpace(p) for p in pts]
    for i in range(4):
        sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % 4])
    funzioni.append(estrudi(sk.profiles.item(0), OP_TAGLIA, H - FERMO, [manicotto]))

    # foro della spina, attraverso la guida (direzione tangente = Y)
    r_spina = r_fondo + CANALE_PROFONDO + (r_est + GUIDA_ALTEZZA - r_fondo - CANALE_PROFONDO) / 2
    z_spina = H - Z_SPINA_DAL_BORDO
    sk = root.sketches.add(root.xZConstructionPlane)
    sk.name = "Foro spina"
    centro = sk.modelToSketchSpace(adsk.core.Point3D.create(cm(r_spina), 0, cm(z_spina)))
    sk.sketchCurves.sketchCircles.addByCenterRadius(centro, cm(D_FORO_SPINA / 2))
    lungo_foro = 2 * max(abs(y_guida[0]), abs(y_guida[1])) + 4
    funzioni.append(estrudi(sk.profiles.item(0), OP_TAGLIA, lungo_foro,
                            [manicotto], simmetrico=True))

    if N_PINNE > 1:
        ent = adsk.core.ObjectCollection.create()
        for f in funzioni:
            ent.add(f)
        serie = root.features.circularPatternFeatures
        inp = serie.createInput(ent, root.zConstructionAxis)
        inp.quantity = adsk.core.ValueInput.createByReal(N_PINNE)
        inp.totalAngle = adsk.core.ValueInput.createByString("360 deg")
        inp.isSymmetric = False
        inp.patternComputeOption = adsk.fusion.PatternComputeOptions.IdenticalPatternCompute
        serie.add(inp)

    # ---- pinna (montata nella guida a +X) -------------------------------
    r_radice = r_fondo + 0.2
    r_punta = r_est + ALTEZZA_PINNA
    sk = root.sketches.add(root.xZConstructionPlane)
    sk.name = "Pinna"
    vertici = [(r_radice, H), (r_punta, H - FRECCIA),
               (r_punta, H - FRECCIA - PUNTA), (r_radice, H - RADICE)]
    pts = [sk.modelToSketchSpace(adsk.core.Point3D.create(cm(r), 0, cm(z))) for r, z in vertici]
    for i in range(4):
        sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % 4])
    pinna = estrudi(sk.profiles.item(0), OP_NUOVO, SPESSORE_PINNA, simmetrico=True).bodies.item(0)
    pinna.name = "Pinna"

    # linguetta: entra nel canale largo, appoggia sul fermo. Lo schizzo sta su
    # un piano parallelo a XZ nel centro della linguetta (y_c), poi estrusione
    # simmetrica. Il verso dello scostamento del piano dipende dalla normale
    # del piano XZ: si controlla e, se serve, si inverte.
    prof_ling = CANALE_PROFONDO - 2 * 0.2
    y_c = (y_ling[0] + y_ling[1]) / 2
    pin = piani.createInput()
    pin.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(cm(y_c)))
    piano_ling = piani.add(pin)
    if abs(piano_ling.geometry.origin.y - cm(y_c)) > 1e-6:
        piano_ling.deleteMe()
        pin = piani.createInput()
        pin.setByOffset(root.xZConstructionPlane, adsk.core.ValueInput.createByReal(-cm(y_c)))
        piano_ling = piani.add(pin)
    sk = root.sketches.add(piano_ling)
    sk.name = "Linguetta"
    pts = [sk.modelToSketchSpace(adsk.core.Point3D.create(cm(x), cm(y_c), cm(z)))
           for x, z in ((r_radice, FERMO), (r_radice + prof_ling, FERMO),
                        (r_radice + prof_ling, H), (r_radice, H))]
    for i in range(4):
        sk.sketchCurves.sketchLines.addByTwoPoints(pts[i], pts[(i + 1) % 4])
    estrudi(sk.profiles.item(0), OP_UNISCI, largh_ling, [pinna], simmetrico=True)

    # foro della spina anche nella pinna
    sk = root.sketches.add(root.xZConstructionPlane)
    sk.name = "Foro spina pinna"
    centro = sk.modelToSketchSpace(adsk.core.Point3D.create(cm(r_spina), 0, cm(z_spina)))
    sk.sketchCurves.sketchCircles.addByCenterRadius(centro, cm(D_FORO_SPINA / 2))
    estrudi(sk.profiles.item(0), OP_TAGLIA, lungo_foro, [pinna], simmetrico=True)

    # ---- esportazione ---------------------------------------------------
    export = design.exportManager
    for corpo, nome_file in ((manicotto, FILE_MANICOTTO), (pinna, FILE_PINNA)):
        opz = export.createSTLExportOptions(corpo, nome_file)
        opz.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        export.execute(opz)

    # le altre pinne solo per vederle montate (non vengono esportate)
    if N_PINNE > 1:
        ent = adsk.core.ObjectCollection.create()
        ent.add(pinna)
        serie = root.features.circularPatternFeatures
        inp = serie.createInput(ent, root.zConstructionAxis)
        inp.quantity = adsk.core.ValueInput.createByReal(N_PINNE)
        inp.totalAngle = adsk.core.ValueInput.createByString("360 deg")
        serie.add(inp)

    app.activeViewport.fit()
    print(f"Porta-pinne modulare creato: foro {2 * r_int:.2f} mm, {N_PINNE} guide")
    print(f"Manicotto {manicotto.volume * 1.27:.0f} g, pinna {pinna.volume * 1.27:.0f} g l'una (PETG)")
    print("STL:", FILE_MANICOTTO, "e", FILE_PINNA)
