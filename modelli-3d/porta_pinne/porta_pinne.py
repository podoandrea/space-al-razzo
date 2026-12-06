"""
porta_pinne.py - script per Autodesk Fusion
-------------------------------------------
Crea il porta-pinne del razzo SPACE AL: un manicotto che si infila sulla
bottiglia con 3 pinne trapezoidali gia' allineate, e lo esporta in STL.

Uso: in Fusion, Utilita' > Componenti aggiuntivi > Scripts e componenti
aggiuntivi > "+" accanto a "I miei script" > scegli la cartella porta_pinne
> seleziona porta_pinne > Esegui.

Per cambiare le misure: modifica i valori qui sotto (in millimetri) e
riesegui lo script. Ogni esecuzione crea un nuovo disegno.

Orientamento: asse Z = asse del razzo, la punta del razzo verso +Z.
Il manicotto va infilato con il bordo inferiore (Z = 0) dove la bottiglia
inizia a restringersi verso il collo: le pinne sporgono oltre, verso
l'ugello, senza toccare la bottiglia.
"""

import math
import os
import traceback

import adsk.core
import adsk.fusion

# ---------------------------------------------------------------------
# MISURE (mm) - misura la tua bottiglia con il calibro!
# ---------------------------------------------------------------------
CIRCONFERENZA_INTERNA = 280.0  # circonferenza del foro del manicotto (cola Conad 1,5 L)
SPESSORE_MANICOTTO = 1.2  # versione alleggerita (era 2,0)
ALTEZZA_MANICOTTO = 50.0  # lunghezza del manicotto lungo la bottiglia (era 60)

N_PINNE = 3
RADICE = 110.0            # lato della pinna attaccato al corpo
PUNTA = 50.0              # lato esterno della pinna
ALTEZZA_PINNA = 80.0      # quanto sporge dal manicotto
FRECCIA = 50.0            # di quanto la punta e' spostata all'indietro rispetto alla radice
SPESSORE_PINNA = 2.0      # (era 2,5)

# Dove salvare l'STL (stessa cartella dello script)
FILE_STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "porta_pinne.stl")


def cm(mm):
    """L'API di Fusion lavora in centimetri."""
    return mm / 10.0


def run(_context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        root = design.rootComponent
        estrusioni = root.features.extrudeFeatures

        r_int = CIRCONFERENZA_INTERNA / math.pi / 2  # 280 mm -> foro da 89,13 mm
        r_est = r_int + SPESSORE_MANICOTTO

        # ---- manicotto: corona circolare estrusa ----------------------
        schizzo = root.sketches.add(root.xYConstructionPlane)
        schizzo.name = "Manicotto"
        centro = adsk.core.Point3D.create(0, 0, 0)
        schizzo.sketchCurves.sketchCircles.addByCenterRadius(centro, cm(r_int))
        schizzo.sketchCurves.sketchCircles.addByCenterRadius(centro, cm(r_est))
        corona = next(p for p in schizzo.profiles if p.profileLoops.count == 2)
        inp = estrusioni.createInput(corona, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp.setDistanceExtent(False, adsk.core.ValueInput.createByReal(cm(ALTEZZA_MANICOTTO)))
        manicotto = estrusioni.add(inp)
        corpo = manicotto.bodies.item(0)
        corpo.name = "Porta pinne"

        # ---- una pinna: trapezio nel piano XZ, unito al manicotto -----
        schizzo = root.sketches.add(root.xZConstructionPlane)
        schizzo.name = "Pinna"
        r_radice = r_int + SPESSORE_MANICOTTO / 2  # dentro la parete: si salda al manicotto
        r_punta = r_est + ALTEZZA_PINNA
        z_alto = ALTEZZA_MANICOTTO
        vertici_modello = [
            (r_radice, z_alto),                         # radice, bordo d'attacco
            (r_punta, z_alto - FRECCIA),                # punta, bordo d'attacco
            (r_punta, z_alto - FRECCIA - PUNTA),        # punta, bordo d'uscita
            (r_radice, z_alto - RADICE),                # radice, bordo d'uscita
        ]
        punti = [
            schizzo.modelToSketchSpace(adsk.core.Point3D.create(cm(r), 0, cm(z)))
            for r, z in vertici_modello
        ]
        linee = schizzo.sketchCurves.sketchLines
        for i in range(4):
            linee.addByTwoPoints(punti[i], punti[(i + 1) % 4])
        profilo = schizzo.profiles.item(0)
        inp = estrusioni.createInput(profilo, adsk.fusion.FeatureOperations.JoinFeatureOperation)
        inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(cm(SPESSORE_PINNA)), True)
        inp.participantBodies = [corpo]
        pinna = estrusioni.add(inp)

        # ---- le altre pinne: serie circolare attorno all'asse ---------
        if N_PINNE > 1:
            entita = adsk.core.ObjectCollection.create()
            entita.add(pinna)
            serie = root.features.circularPatternFeatures
            inp = serie.createInput(entita, root.zConstructionAxis)
            inp.quantity = adsk.core.ValueInput.createByReal(N_PINNE)
            inp.totalAngle = adsk.core.ValueInput.createByString("360 deg")
            inp.isSymmetric = False
            serie.add(inp)

        # ---- esportazione STL -----------------------------------------
        export = design.exportManager
        opzioni = export.createSTLExportOptions(corpo, FILE_STL)
        opzioni.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        export.execute(opzioni)

        app.activeViewport.fit()
        ui.messageBox(
            f"Porta-pinne creato.\n\n"
            f"Foro: circonferenza {CIRCONFERENZA_INTERNA:.0f} mm, diametro {2 * r_int:.2f} mm\n"
            f"{N_PINNE} pinne: radice {RADICE:.0f}, punta {PUNTA:.0f}, "
            f"altezza {ALTEZZA_PINNA:.0f} mm\n\n"
            f"STL salvato in:\n{FILE_STL}"
        )
    except Exception:  # noqa: BLE001 - qualsiasi errore va mostrato in Fusion
        ui.messageBox("Errore nello script:\n" + traceback.format_exc())
