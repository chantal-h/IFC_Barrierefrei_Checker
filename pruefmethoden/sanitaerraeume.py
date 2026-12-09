# ==================================================
# IMPORTE
# ==================================================
import math
import re
import ifcopenshell
from konfiguration import load_config
from ifcopenshell.util.element import get_psets
from ifcopenshell.util.unit import get_project_unit, get_prefix_multiplier

# ==========================================
# 1. SANITÄRRÄUME ERKENNEN
# ==========================================
SUCHBEGRIFFE = [
    "wc",
    "bad",
    "badezimmer",
    "dusche",
    "duschraum",
    "sanitär",
    "sanitärraum",
    "sanitaerraum",
    "nasszelle",
    "toilette",
    "toilet",
    "bathroom",
    "shower",
    "restroom",
]


def ist_sanitaerraum(raum):
    text = (f"{raum.Name or ''} " f"{raum.LongName or ''}").casefold()
    for begriff in SUCHBEGRIFFE:
        muster = r"(?<![a-zäöü])" + re.escape(begriff) + r"(?![a-zäöü])"
        if re.search(muster, text):
            return True
    return False


# ==========================================
# 2. FLÄCHENEINHEIT UMGERECHNET IN M²
# ==========================================
def flaechenfaktor(unit):
    if unit is None:
        raise ValueError("Keine Flächeneinheit vorhanden.")
    if unit.UnitType != "AREAUNIT":
        raise ValueError("Keine gültige Flächeneinheit.")

    # Metrische Flächeneinheiten
    if unit.is_a("IfcSIUnit") and unit.Name == "SQUARE_METRE":
        faktor = get_prefix_multiplier(unit.Prefix) if unit.Prefix else 1.0
        return faktor**2
    raise ValueError("Flächeneinheit wird noch nicht unterstützt.")


# ==========================================
# 3. NETTO-BODENFLÄCHE AUSLESEN
# ==========================================
def get_net_floor_area(model, raum):
    quantities = get_psets(raum, qtos_only=True)
    werte = []
    for name in ["Qto_SpaceBaseQuantities", "BaseQuantities"]:
        daten = quantities.get(name)
        if not daten:
            continue
        qto = model.by_id(daten["id"])
        for quantity in qto.Quantities:
            if quantity.Name != "NetFloorArea":
                continue
            if not quantity.is_a("IfcQuantityArea"):
                continue
            try:
                raw = float(quantity.AreaValue)

                # Eigene Mengeneinheit hat Vorrang
                unit = quantity.Unit
                if unit is None:
                    unit = get_project_unit(model, "AREAUNIT")
                faktor = flaechenfaktor(unit)
                flaeche = raw * faktor
                if not math.isfinite(flaeche) or flaeche <= 0:
                    return None, "Ungültige Nutzfläche"
                werte.append((flaeche, name))
            except (ValueError, TypeError, AttributeError, RuntimeError) as error:
                return None, str(error)
    if not werte:
        return None, "NetFloorArea fehlt im IFC"

    # Widersprüchliche Flächenangaben erkennen
    erster_wert, quelle = werte[0]
    for wert, _ in werte:
        if not math.isclose(wert, erster_wert, rel_tol=0, abs_tol=1e-6):
            return (None, "Widersprüchliche Flächenangaben")
    return erster_wert, quelle

# ==========================================
# GEOMETRISCHE RAUMABMESSUNGEN BESTIMMEN
# ==========================================

def rechteck_abmessungen(grundriss):
    # Nur gültige, zusammenhängende Grundrisse
    # ohne innere Aussparungen berücksichtigen
    if grundriss is None or grundriss.is_empty:
        return None

    if grundriss.geom_type != "Polygon":
        return None

    if not grundriss.is_valid or grundriss.interiors:
        return None

    # Gedrehtes umschliessendes Rechteck bestimmen
    rechteck = grundriss.minimum_rotated_rectangle

    if rechteck.geom_type != "Polygon":
        return None

    if rechteck.area <= 0:
        return None

    # Prüfen, ob der Raum annähernd rechteckig ist
    abweichung = abs(rechteck.area - grundriss.area)

    if abweichung / rechteck.area > 0.001:
        return None

    if grundriss.boundary.hausdorff_distance(
        rechteck.boundary
    ) > 0.002:
        return None

    # Seitenlängen des Rechtecks berechnen
    punkte = list(rechteck.exterior.coords)

    seiten = [
        math.hypot(
            punkte[i + 1][0] - punkte[i][0],
            punkte[i + 1][1] - punkte[i][1]
        )
        for i in range(4)
    ]

    breite = min(seiten)
    laenge = max(seiten)

    return breite, laenge

# ==========================================
# 4. SANITÄRRAUMPRÜFUNG
# ==========================================
def pruefe_sanitaer_nutzflaeche(models, ifc_paths, regel, vergleich, geschoss):
    soll = float(regel["Grenzwert"])
    op = regel["Operator"]
    if (
        regel["IFC_Klasse"] != "IfcSpace"
        or regel["Eigenschaft"] != "NetFloorArea"
        or regel["Einheit"] != "m²"
        or op not in (">=", "<=", ">", "<", "==")
        or not math.isfinite(soll)
        or soll <= 0
    ):
        raise ValueError("Ungültige Sanitärraumregel.")
    ergebnisse = []
    for model, path in zip(models, ifc_paths):
        for raum in model.by_type("IfcSpace"):

            # Ausschliesslich mögliche
            # Sanitärräume berücksichtigen
            if not ist_sanitaerraum(raum):
                continue
            ist, quelle = get_net_floor_area(model, raum)
            status = "Nicht prüfbar"
            bemerkung = quelle
            if ist is not None:
                if vergleich(ist, soll, op):
                    status = "Vorprüfung bestanden"
                else:
                    status = "Vorprüfung nicht bestanden"
                bemerkung = (
                    "Flächen-Vorprüfung anhand "
                    "der IFC-Netto-Bodenfläche. "
                    "Raumnutzung anhand des Namens "
                    "vermutet. Freie Bewegungsfläche "
                    "nicht überprüft."
                )
            ergebnisse.append(
                {
                    "Regel": regel["ID"],
                    "Prüfbezeichnung": regel["Prüfbezeichnung"],
                    "Modell": str(path),
                    "IFC_Klasse": "IfcSpace",
                    "Bauteil": (raum.LongName or raum.Name),
                    "Raumnummer": raum.Name,
                    "GlobalId": raum.GlobalId,
                    "Geschoss": geschoss(raum),
                    "X": None,
                    "Y": None,
                    "Z": None,
                    "Sollwert": soll,
                    "Istwert": ist,
                    "Einheit": "m²",
                    "Operator": op,
                    "Eigenschaft": "NetFloorArea",
                    "Datenquelle": quelle,
                    "Vorprüfung": status,
                    "Normprüfung": "Nicht prüfbar",
                    "Raumkandidaten": "",
                    "Raumzuordnung": "Anhand Raumname vermutet",
                    "Bemerkung": bemerkung,
                }
            )
    return ergebnisse


# ==========================================
# 5. DATENANALYSE ALLER IFC-RÄUME
# ==========================================
def analyse_sanitaerraeume(ifc_paths):
    total = 0
    kandidaten = 0
    mit_flaeche = 0
    for path in ifc_paths:
        model = ifcopenshell.open(path)
        print("\nIFC-MODELL:", path)
        for raum in model.by_type("IfcSpace"):
            total += 1
            sanitaer = ist_sanitaerraum(raum)
            if sanitaer:
                kandidaten += 1
            flaeche, quelle = get_net_floor_area(model, raum)
            if flaeche is not None:
                mit_flaeche += 1
                flaechen_text = f"{flaeche:.3f} m²"
            else:
                flaechen_text = "Nicht prüfbar"
            print(
                f"{raum.Name} | "
                f"{raum.LongName} | "
                f"{flaechen_text} | "
                f"Sanitärkandidat: "
                f"{'Ja' if sanitaer else 'Nein'} | "
                f"{quelle}"
            )
    print("\nZUSAMMENFASSUNG")
    print("Räume insgesamt:", total)
    print("Räume mit gültiger Nutzfläche:", mit_flaeche)
    print("Mögliche Sanitärräume:", kandidaten)


# ==========================================
# 6. DATENANALYSE STARTEN
# ==========================================
if __name__ == "__main__":
    config = load_config()
    analyse_sanitaerraeume(config["ifc_paths"])
