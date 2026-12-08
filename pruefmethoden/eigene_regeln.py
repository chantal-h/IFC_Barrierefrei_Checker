
"""Numerische IFC-Attributprüfungen für persönliche Regeln."""

import math
import operator

from ifcopenshell.util.unit import calculate_unit_scale

from ifcopenshell.util.element import (
    get_container,
    get_aggregate
)

from ifcopenshell.util.placement import (
    get_local_placement
)

from regeldatenbank.speicher import (
    BAUTEILE,
    MESSGROESSEN,
    OPERATOREN
)

from pruefmethoden.sanitaerraeume import (
    pruefe_sanitaer_nutzflaeche
)

# Umrechnungsfaktoren in Meter

EINHEIT_IN_M = {
    "m": 1.0,
    "cm": 0.01,
    "mm": 0.001
}


# Vergleichsoperatoren

VERGLEICHE = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq
}


def vergleich(ist_m, soll_m, op):

    # Kleine Toleranz gegen numerische
    # Rundungsfehler, nicht bauliche Toleranz

    if math.isclose(
        ist_m,
        soll_m,
        rel_tol=0,
        abs_tol=1e-9
    ):

        return op in (">=", "<=", "==")

    return VERGLEICHE[op](ist_m, soll_m)


# Geschosszuordnung ermitteln

def geschoss(element):

    current = element
    seen = set()

    while current is not None and current.id() not in seen:

        seen.add(current.id())

        storey = (
            current
            if current.is_a("IfcBuildingStorey")
            else get_container(
                current,
                ifc_class="IfcBuildingStorey"
            )
        )

        if storey is not None:

            return str(
                storey.Name
                or storey.LongName
                or storey.GlobalId
            ).strip()

        current = get_aggregate(current)

    return None


# Persönliche Regel ausführen

def pruefe_eigene_regel(models, ifc_paths, regel):
    if (
        regel["Prüfmethode"]
        == "sanitaer_nutzflaeche"
    ):

        return pruefe_sanitaer_nutzflaeche(
            models,
            ifc_paths,
            regel,
            vergleich,
            geschoss
        )
    klasse = regel["IFC_Klasse"]
    eigenschaft = regel["Eigenschaft"]
    op = regel["Operator"]
    einheit = regel["Einheit"]
    soll = float(regel["Grenzwert"])

    # Regel kontrollieren

    if (
        klasse not in BAUTEILE.values()
        or eigenschaft not in MESSGROESSEN.values()
        or op not in OPERATOREN.values()
        or einheit not in EINHEIT_IN_M
        or regel["Prüfmethode"] not in {
            "door_overall_width",
            "ifc_attribute"
        }
        or not math.isfinite(soll)
        or soll <= 0
    ):

        raise ValueError(
            f"Nicht unterstützte oder ungültige Regel: "
            f"{regel['ID']}"
        )

    # Grenzwert in Meter umrechnen

    faktor = EINHEIT_IN_M[einheit]
    soll_m = soll * faktor

    ergebnisse = []

    # IFC-Modelle durchgehen

    for model, path in zip(models, ifc_paths):

        scale = calculate_unit_scale(model)

        if not math.isfinite(scale) or scale <= 0:

            raise ValueError(
                f"Ungültige IFC-Längeneinheit: {path}"
            )

        for element in model.by_type(klasse):

            raw = getattr(
                element,
                eigenschaft,
                None
            )

            ist_m = None

            if raw is not None:

                try:

                    value = float(raw) * scale

                    if math.isfinite(value) and value > 0:
                        ist_m = value

                except (
                    ValueError,
                    TypeError,
                    OverflowError
                ):

                    pass

            status = "Nicht prüfbar"

            bemerkung = (
                f"IFC-Attribut {eigenschaft} "
                "fehlt oder ist ungültig."
            )

            # SOLL-IST-Vergleich

            if ist_m is not None:

                status = (
                    "Vorprüfung bestanden"
                    if vergleich(ist_m, soll_m, op)
                    else "Vorprüfung nicht bestanden"
                )

                bemerkung = (
                    "Individuelle Attribut-Vorprüfung; "
                    "nutzbare Abmessung und "
                    "Normkonformität nicht bestätigt."
                )

            # Koordinaten ermitteln

            x = y = z = None

            placement = getattr(
                element,
                "ObjectPlacement",
                None
            )

            if (
                placement is not None
                and placement.is_a("IfcLocalPlacement")
            ):

                try:

                    matrix = get_local_placement(
                        placement
                    )

                    x, y, z = [
                        round(
                            float(matrix[i, 3]) * scale,
                            3
                        )
                        for i in range(3)
                    ]

                except (
                    ValueError,
                    TypeError,
                    AttributeError,
                    RuntimeError,
                    NotImplementedError
                ):

                    pass

            # Einheitliche Ergebnisstruktur

            ergebnisse.append({

                "Regel": regel["ID"],

                "Prüfbezeichnung":
                    regel["Prüfbezeichnung"],

                "Modell": str(path),

                "IFC_Klasse": klasse,

                "Bauteil": element.Name,

                "GlobalId": element.GlobalId,

                "Geschoss": geschoss(element),

                "X": x,
                "Y": y,
                "Z": z,

                "Sollwert": soll,

                "Istwert": (
                    None
                    if ist_m is None
                    else ist_m / faktor
                ),

                "Gesamtbreite": (
                    ist_m
                    if eigenschaft == "OverallWidth"
                    else None
                ),

                "Einheit": einheit,

                "Operator": op,

                "Eigenschaft": eigenschaft,

                "Vorprüfung": status,

                "Normprüfung": "Nicht prüfbar",

                "Raumkandidaten": "",

                "Raumzuordnung": "Nicht untersucht",

                "Bemerkung": bemerkung

            })

    return ergebnisse
