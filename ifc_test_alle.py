# ifc_test_alle.py
# Test: alle IFC-Dateien aus dem Ordner einlesen und vergleichen
from collections import Counter
from pathlib import Path

import ifcopenshell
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


def main():
    dateien = sorted(ORDNER.glob("*.ifc"))
    print(f"Gefundene IFC-Dateien in {ORDNER}: {len(dateien)}")

    alle_ids = {}
    klassen_der_ids = {}
    uebersicht = []

    for datei in dateien:
        print("\n==============================")
        print(f"Lade: {datei.name}")

        model = ifcopenshell.open(str(datei))
        unit_scale = calculate_unit_scale(model)

        print("Schema:", model.schema)
        print("Einheit (Faktor zu Meter):", unit_scale)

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
        uebersicht.append((datei.name, bereich))

        for produkt in model.by_type("IfcProduct"):
            alle_ids.setdefault(produkt.GlobalId, set()).add(datei.name)
            klassen_der_ids[produkt.GlobalId] = produkt.is_a()

    print("\n==============================")
    print("Positionsbereich je Modell (Meter)")
    for name, bereich in uebersicht:
        if bereich is None:
            print(f"{name}: keine Positionen gefunden")
        else:
            x0, x1, y0, y1, z0, z1 = bereich
            print(f"{name}: X {x0:.1f} bis {x1:.1f} | "
                  f"Y {y0:.1f} bis {y1:.1f} | Z {z0:.1f} bis {z1:.1f}")

    doppelt = [gid for gid, dat in alle_ids.items() if len(dat) > 1]
    print(f"\nGlobalIds, die in mehreren Modellen vorkommen: {len(doppelt)}")
    print(Counter(klassen_der_ids[gid] for gid in doppelt))


if __name__ == "__main__":
    main()