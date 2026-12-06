"""
anelli_prova.py - script per Autodesk Fusion
--------------------------------------------
Cinque anelli sottili con diametri interni diversi, per trovare la misura
esatta del manicotto del porta-pinne prima di stamparlo intero.

Ogni anello ha sull'esterno tante tacche quanto il suo numero (1-5).
Infilali sulla bottiglia: quello che scorre senza ballare e senza forzare
ti dice il diametro interno giusto. Nel porta-pinne metti
    D_BOTTIGLIA = diametro interno dell'anello scelto - 2 * GIOCO
(con GIOCO = 0,4 mm: diametro dell'anello meno 0,8 mm).
"""

import math
import os

import adsk.core
import adsk.fusion

D_INTERNI = [88.6, 89.3, 90.0, 90.7, 91.4]  # mm, anelli 1..5
SPESSORE = 1.2
ALTEZZA = 6.0
DISTANZA = 105.0  # tra i centri degli anelli
R_TACCA = 1.5

FILE_STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "anelli_prova.stl")


def cm(mm):
    return mm / 10.0


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    estrusioni = root.features.extrudeFeatures
    altezza = adsk.core.ValueInput.createByReal(cm(ALTEZZA))

    for n, d_int in enumerate(D_INTERNI, start=1):
        cx = (n - 1) * DISTANZA
        r_int = d_int / 2
        r_est = r_int + SPESSORE

        schizzo = root.sketches.add(root.xYConstructionPlane)
        schizzo.name = f"Anello {n}"
        centro = adsk.core.Point3D.create(cm(cx), 0, 0)
        cerchi = schizzo.sketchCurves.sketchCircles
        cerchi.addByCenterRadius(centro, cm(r_int))
        cerchi.addByCenterRadius(centro, cm(r_est))
        corona = next(p for p in schizzo.profiles if p.profileLoops.count == 2)
        inp = estrusioni.createInput(corona, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        inp.setDistanceExtent(False, altezza)
        anello = estrusioni.add(inp).bodies.item(0)
        anello.name = f"Anello {n} - D {d_int:.1f} mm"

        # n tacche sull'esterno, vicine tra loro
        schizzo = root.sketches.add(root.xYConstructionPlane)
        schizzo.name = f"Tacche {n}"
        for k in range(n):
            a = math.radians(90 + k * 12)
            p = adsk.core.Point3D.create(cm(cx + (r_est + 0.6) * math.cos(a)),
                                         cm((r_est + 0.6) * math.sin(a)), 0)
            schizzo.sketchCurves.sketchCircles.addByCenterRadius(p, cm(R_TACCA))
        profili = adsk.core.ObjectCollection.create()
        for p in schizzo.profiles:
            profili.add(p)
        inp = estrusioni.createInput(profili, adsk.fusion.FeatureOperations.JoinFeatureOperation)
        inp.setDistanceExtent(False, altezza)
        inp.participantBodies = [anello]
        estrusioni.add(inp)

    export = design.exportManager
    opzioni = export.createSTLExportOptions(root, FILE_STL)
    opzioni.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    export.execute(opzioni)
    app.activeViewport.fit()
    print("Anelli creati:", ", ".join(f"{i}) {d:.1f} mm" for i, d in enumerate(D_INTERNI, 1)))
    print("STL:", FILE_STL)
