# ==========================================
# IMPORTE
# ==========================================

import math
from shapely.geometry import Polygon
from shapely.affinity import rotate
from pruefmethoden.sanitaerraeume import rechteck_abmessungen


# ==========================================
# TESTGRUNDRISSE ERSTELLEN
# ==========================================

rechteck = Polygon([
    (0, 0),
    (2.30, 0),
    (2.30, 1.80),
    (0, 1.80)
])

schmal = Polygon([
    (0, 0),
    (3.00, 0),
    (3.00, 1.50),
    (0, 1.50)
])

l_form = Polygon([
    (0, 0),
    (3, 0),
    (3, 1),
    (1.5, 1),
    (1.5, 2),
    (0, 2)
])

testfaelle = [
    ("Rechteck", rechteck, (1.80, 2.30)),
    ("Schmaler Raum", schmal, (1.50, 3.00)),
    ("Gedrehter Raum", rotate(rechteck, 35), (1.80, 2.30)),
    ("L-Form", l_form, None)
]


# ==========================================
# RAUMABMESSUNGEN TESTEN
# ==========================================

for name, grundriss, erwartet in testfaelle:
    ergebnis = rechteck_abmessungen(grundriss)

    print(f"\n{name}")
    print(f"Grundrissfläche: {grundriss.area:.2f} m²")

    if erwartet is None:
        assert ergebnis is None
    else:
        assert ergebnis is not None
        assert all(
            math.isclose(a, b, abs_tol=1e-8)
            for a, b in zip(ergebnis, erwartet)
        )

    if ergebnis is None:
        print("Abmessungen: Nicht bestimmbar")
    else:
        breite, laenge = ergebnis
        print(f"Breite: {breite:.2f} m")
        print(f"Länge: {laenge:.2f} m")

print("\nAlle Geometrietests erfolgreich.")