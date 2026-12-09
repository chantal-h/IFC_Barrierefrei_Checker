# ==================================================
# IMPORTE
# ==================================================
import re
from collections import Counter
import numpy as np
import ifcopenshell
import ifcopenshell.geom
import ifcopenshell.util.unit
from shapely.geometry import Polygon, MultiPoint
from shapely.ops import unary_union

# Wörter, die einen Raum klar als Gang/Korridor/Durchgang kennzeichnen
GANG_STICHWORTE = {"vf", "gang", "korridor", "flur", "eingang", "durchgang", "foyer", "vorraum"}

# Kleine Toleranz für die Kern-Methode (in Metern)
KERN_TOLERANZ = 0.005


# ==================================================
# RAUMEINSTUFUNG
# ==================================================
def einstufung(raum):
    # GANG, wenn ein Stichwort als ganzes Wort in Name oder LongName vorkommt
    text = f"{raum.Name or ''} {raum.LongName or ''}".lower()
    woerter = set(re.findall(r"[a-zäöüß]+", text))
    return "GANG" if woerter & GANG_STICHWORTE else "uebrig"


# ==================================================
# GESCHOSSE AUSLESEN
# ==================================================
def geschosse_des_modells(model):
    # Liste (Höhe in m, Name) aller Geschosse, sortiert nach Höhe
    massstab = ifcopenshell.util.unit.calculate_unit_scale(model)
    liste = []
    for s in model.by_type("IfcBuildingStorey"):
        hoehe = (s.Elevation or 0.0) * massstab
        liste.append((hoehe, s.Name or s.LongName or "?"))
    return sorted(liste)


# ==================================================
# GESCHOSSZUORDNUNG
# ==================================================
def geschoss_nach_hoehe(z, geschosse):
    # Geschoss, dessen Höhe am nächsten unter z liegt (0.5 m Toleranz)
    if not geschosse:
        return "?"
    passend = [g for g in geschosse if g[0] <= z + 0.5]
    return passend[-1][1] if passend else geschosse[0][1]


# ==================================================
# GRUNDRISSGEOMETRIE
# ==================================================
def raum_form(raum, settings):
    # Grundriss (shapely) aus den unteren Dreiecken des Raums + Z unten/oben
    shape = ifcopenshell.geom.create_shape(settings, raum)
    verts = np.array(shape.geometry.verts).reshape(-1, 3)
    faces = np.array(shape.geometry.faces).reshape(-1, 3)
    if len(verts) == 0 or len(faces) == 0:
        return None
    zmin, zmax = verts[:, 2].min(), verts[:, 2].max()
    dreiecke = []
    for f in faces:
        p = verts[f]
        if np.all(p[:, 2] <= zmin + 0.01):
            tri = Polygon(p[:, :2])
            if tri.area > 1e-9:
                dreiecke.append(tri)
    if not dreiecke:
        return None
    grundriss = unary_union(dreiecke).buffer(0.001).buffer(-0.001)
    if grundriss.is_empty:
        return None
    return grundriss, float(zmin), float(zmax)


# ==================================================
# STUETZENGEOMETRIE
# ==================================================
def stuetzen_laden(model, settings):
    # Alle Stützen eines Modells: Liste (Umriss, Z unten, Z oben)
    liste = []
    for s in model.by_type("IfcColumn"):
        try:
            shape = ifcopenshell.geom.create_shape(settings, s)
            verts = np.array(shape.geometry.verts).reshape(-1, 3)
            if len(verts) < 3:
                continue
            huelle = MultiPoint(verts[:, :2]).convex_hull
            if huelle.is_empty or huelle.area <= 0:
                continue
            liste.append((huelle, float(verts[:, 2].min()), float(verts[:, 2].max())))
        except Exception:
            continue
    return liste


# ==================================================
# POLYGONE AUFBEREITEN
# ==================================================
def teile_von(geometrie):
    # Liste der Einzel-Polygone einer Geometrie
    if geometrie is None or geometrie.is_empty:
        return []
    if geometrie.geom_type == "Polygon":
        return [geometrie]
    return [
        g for g in getattr(geometrie, "geoms", []) if g.geom_type == "Polygon" and not g.is_empty
    ]


# ==================================================
# BREITENBERECHNUNG
# ==================================================
def breite_messen(grundriss, nutzflaeche, soll_breite):
    # Mittlere Breite = 2 * Fläche / Umfang des ganzen Raums.
    # Engstellen (Kern-Methode mit Umgehung): Raum und nutzbare Fläche
    # (Raum minus Stützen) werden um die halbe Sollbreite geschrumpft.
    # Zu jedem Teil des Referenz-Kerns (ohne Stützen) muss es einen Teil
    # des Kerns mit Stützen geben, der ihn zu mindestens 80 % durchquert.
    # Dann gibt es einen Weg in Sollbreite, auch um Stützen herum.
    mittlere_breite = 2 * grundriss.area / grundriss.length
    radius = soll_breite / 2 - KERN_TOLERANZ
    ref_teile = teile_von(grundriss.buffer(-radius))
    kern_teile = teile_von(nutzflaeche.buffer(-radius))
    if not ref_teile:
        return mittlere_breite, 1  # nirgends passt die Sollbreite

    def diagonale(g):
        x0, y0, x1, y1 = g.bounds
        return ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5

    engstellen = 0
    for ref in ref_teile:
        durchgang = any(
            k.intersects(ref) and diagonale(k) >= 0.8 * diagonale(ref) for k in kern_teile
        )
        if not durchgang:
            engstellen += 1
    return mittlere_breite, engstellen


# ==================================================
# KORRIDORDATEN AUSLESEN
# ==================================================
def get_corridor_data(ifc_paths, soll_breite=1.20, models=None):
    # Liest alle Räume und gibt die Eingabeliste für den Korridor-Checker
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    # Bereits geladene IFC-Modelle weiterverwenden
    if models is None:
        modelle = [(pfad, ifcopenshell.open(pfad)) for pfad in ifc_paths]
    else:
        if len(models) != len(ifc_paths):
            raise ValueError("IFC-Modelle und Dateipfade " "stimmen nicht überein.")
        modelle = list(zip(ifc_paths, models))

    # Stützen aus allen Modellen sammeln (z.B. aus dem Tragwerk)
    stuetzen = []
    for pfad, model in modelle:
        stuetzen += stuetzen_laden(model, settings)
    print(f"Stützen geladen: {len(stuetzen)}")
    daten = []
    for pfad, model in modelle:
        geschosse = geschosse_des_modells(model)
        for raum in model.by_type("IfcSpace"):
            try:
                form = raum_form(raum, settings)
            except Exception:
                form = None
            if form is None:
                continue
            grundriss, zmin, zmax = form

            # Stützen, die im Raum stehen (Höhe überlappt + Fläche schneidet)
            im_raum = [
                h
                for (h, z0, z1) in stuetzen
                if z0 < zmax and z1 > zmin and h.intersection(grundriss).area > 0.01
            ]
            nutzflaeche = grundriss
            if im_raum:
                nutzflaeche = grundriss.difference(unary_union(im_raum))
            breite, engstellen = breite_messen(grundriss, nutzflaeche, soll_breite)
            mitte = grundriss.centroid
            daten.append(
                {
                    "Modell": pfad,
                    "Name": f"{raum.Name or ''} | {raum.LongName or ''}",
                    "GlobalId": raum.GlobalId,
                    "Geschoss": geschoss_nach_hoehe(zmin, geschosse),
                    "X": round(mitte.x, 2),
                    "Y": round(mitte.y, 2),
                    "Z": round(zmin, 2),
                    "Einstufung": einstufung(raum),
                    "Breite": round(breite, 2),
                    "Engstellen": engstellen,
                    "Hoehe": round(zmax - zmin, 2),
                    "Stuetzen": len(im_raum),
                }
            )
    return daten


if __name__ == "__main__":
    # Test: Räume lesen und direkt mit den Regeln R002/R003 prüfen
    import pandas as pd
    from konfiguration import load_config
    from pruefmethoden.korridore import check_corridor_width, check_corridor_height

    config = load_config()
    rules = pd.read_excel(config["rules_path"], sheet_name="Pruefregeln", header=3)
    daten = get_corridor_data(config["korridor_ifc_paths"])
    ergebnisse = check_corridor_width(daten, rules) + check_corridor_height(daten, rules)
    print("Zusammenfassung (Regel, Einstufung, Vorprüfung):")
    zaehler = Counter((e["Regel"], e["Einstufung"], e["Vorprüfung"]) for e in ergebnisse)
    for schluessel, anzahl in sorted(zaehler.items()):
        print(f"  {anzahl}x {schluessel}")
    print("-" * 60)
    print("Nur Gänge (GANG): Geschoss | Name | Breite | Engstellen | Stützen im Raum")
    for d in daten:
        if d["Einstufung"] == "GANG":
            print(
                f"{d['Geschoss']} | {d['Name']} | {d['Breite']} | {d['Engstellen']} | {d['Stuetzen']}"
            )
