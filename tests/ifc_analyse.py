# ifc_test_alle.py
# Test: alle IFC-Dateien aus dem Ordner einlesen und vergleichen
# ==================================================
# IMPORTE
# ==================================================
from collections import Counter
from pathlib import Path
import ifcopenshell
import ifcopenshell.geom
from ifcopenshell.util.unit import calculate_unit_scale
from ifcopenshell.util.placement import get_local_placement

ORDNER = Path("01_ifc_modelle")
KLASSEN = [
    "IfcBuildingStorey",
    "IfcSpace",
    "IfcDoor",
    "IfcWall",
    "IfcSlab",
    "IfcColumn",
    "IfcBeam",
    "IfcStair",
    "IfcRamp",
    "IfcTransportElement",
]


# ==================================================
# POSITIONSANALYSE
# ==================================================
def positionsbereich(model, unit_scale):
    xs, ys, zs = [], [], []
    for produkt in model.by_type("IfcProduct"):
        if produkt.ObjectPlacement is None:
            continue
        try:
            matrix = get_local_placement(produkt.ObjectPlacement)
        except Exception:
            continue
        xs.append(matrix[0][3] * unit_scale)
        ys.append(matrix[1][3] * unit_scale)
        zs.append(matrix[2][3] * unit_scale)
    if not xs:
        return None
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


# ==================================================
# GEOMETRIEANALYSE
# ==================================================
def geometriebereich(model, settings, maximal=100):
    elemente = [e for e in model.by_type("IfcElement") if e.Representation is not None]
    if not elemente:
        return None
    schritt = max(1, len(elemente) // maximal)
    xs, ys, zs = [], [], []
    anzahl = 0
    for element in elemente[::schritt][:maximal]:
        try:
            shape = ifcopenshell.geom.create_shape(settings, element)
        except Exception:
            continue
        verts = shape.geometry.verts
        xs.extend(verts[0::3])
        ys.extend(verts[1::3])
        zs.extend(verts[2::3])
        anzahl += 1
    if not xs:
        return None
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), anzahl)


# ==================================================
# IFC-ANALYSE AUSFUEHREN
# ==================================================
def main():
    dateien = sorted(ORDNER.glob("*.ifc"))
    print(f"Gefundene IFC-Dateien in {ORDNER}: {len(dateien)}")
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)
    alle_ids = {}
    klassen_der_ids = {}
    uebersicht = []
    kurzliste = []
    for datei in dateien:
        print("\n==============================")
        print(f"Lade: {datei.name}")
        model = ifcopenshell.open(str(datei))
        unit_scale = calculate_unit_scale(model)
        print("Schema:", model.schema)
        print("Einheit (Faktor zu Meter):", unit_scale)
        kurzliste.append((datei.name, model.schema, unit_scale))
        for klasse in KLASSEN:
            anzahl = len(model.by_type(klasse))
            if anzahl > 0:
                print(f"  {klasse}: {anzahl}")
        print("Geschosse:")
        for storey in model.by_type("IfcBuildingStorey"):
            hoehe = storey.Elevation
            if hoehe is not None:
                hoehe = round(hoehe * unit_scale, 3)
            print(f"  {storey.Name} (Hoehe {hoehe} m)")
        bereich = positionsbereich(model, unit_scale)
        geo = geometriebereich(model, settings)
        uebersicht.append((datei.name, bereich, geo))
        for produkt in model.by_type("IfcProduct"):
            alle_ids.setdefault(produkt.GlobalId, set()).add(datei.name)
            klassen_der_ids[produkt.GlobalId] = produkt.is_a()
    print("\n==============================")
    print("Positionsbereich je Modell (Meter)")
    for name, bereich, geo in uebersicht:
        print(f"\n{name}")
        if bereich is None:
            print("  Einfuegepunkte: keine Positionen gefunden")
        else:
            x0, x1, y0, y1, z0, z1 = bereich
            print(
                f"  Einfuegepunkte: X {x0:.1f} bis {x1:.1f} | "
                f"Y {y0:.1f} bis {y1:.1f} | Z {z0:.1f} bis {z1:.1f}"
            )
        if geo is None:
            print("  Geometrie: nicht ermittelbar")
        else:
            x0, x1, y0, y1, z0, z1, n = geo
            print(
                f"  Geometrie ({n} Bauteile): X {x0:.1f} bis {x1:.1f} | "
                f"Y {y0:.1f} bis {y1:.1f} | Z {z0:.1f} bis {z1:.1f}"
            )
    doppelt = [gid for gid, dat in alle_ids.items() if len(dat) > 1]
    print(f"\nGlobalIds, die in mehreren Modellen vorkommen: {len(doppelt)}")
    print(Counter(klassen_der_ids[gid] for gid in doppelt))
    print("\n==============================")
    print("Kurzuebersicht: Modell | Schema | Einheit (Faktor zu Meter)")
    for name, schema, skala in kurzliste:
        print(f"{name} | {schema} | {skala}")


if __name__ == "__main__":
    main()
