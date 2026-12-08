
import math

from ifc_daten.raumgeometrie import (
    get_corridor_data,
    einstufung
)


from pruefmethoden.eigene_regeln import geschoss


# ==========================================
# GEMEINSAME KORRIDORPRÜFUNG
# R002 + R003
# ==========================================

def _lade_regel(rules, regel_id):
    """Holt den Grenzwert einer Regel. Gibt None zurück, wenn die Regel nicht aktiv ist."""
    rule = rules.loc[rules["ID"] == regel_id].iloc[0]

    if rule["Aktiv"] != "Ja":
        return None

    if rule["Operator"] != ">=" or rule["Einheit"] != "m":
        raise ValueError(f"Prüfregel {regel_id} kontrollieren")

    return float(rule["Grenzwert"])


def _ergebnis(regel_id, raum, limit, istwert, status, hinweis):
    """Baut eine Ergebniszeile im selben Aufbau wie die Türprüfung."""
    return {
        "Regel": regel_id,
        "Modell": raum["Modell"],
        "Bauteil": raum["Name"],
        "GlobalId": raum["GlobalId"],
        "Geschoss": raum["Geschoss"],
        "X": raum["X"],
        "Y": raum["Y"],
        "Z": raum["Z"],
        "Sollwert": limit,
        "Istwert": istwert,
        "Einheit": "m",
        "Einstufung": raum["Einstufung"],
        "Hinweis": hinweis,
        "Vorprüfung": status,
        "Normprüfung": "Nicht prüfbar",
    }


def check_corridor_width(corridor_data, rules):
    """R002: nutzbare Breite (mittlere Breite) und Engstellen."""
    limit = _lade_regel(rules, "R002")
    if limit is None:
        return []

    results = []
    for raum in corridor_data:
        breite = raum["Breite"]
        engstellen = raum.get("Engstellen") or 0
        hinweis = ""

        if breite is None:
            status = "Nicht prüfbar"
        elif engstellen > 0:
            status = "Vorprüfung nicht bestanden"
            hinweis = f"{engstellen} Engstelle(n) unter {limit:.2f} m"
        elif breite >= limit:
            status = "Vorprüfung bestanden"
        else:
            status = "Vorprüfung nicht bestanden"
            hinweis = "mittlere Breite unter Sollwert"

        results.append(_ergebnis("R002", raum, limit, breite, status, hinweis))
    return results


def check_corridor_height(corridor_data, rules):
    """R003: Höhe des Raums (Näherung, noch nicht die freie Durchgangshöhe)."""
    limit = _lade_regel(rules, "R003")
    if limit is None:
        return []

    results = []
    for raum in corridor_data:
        hoehe = raum["Hoehe"]
        hinweis = ""

        if hoehe is None:
            status = "Nicht prüfbar"
        elif hoehe >= limit:
            status = "Vorprüfung bestanden"
        else:
            status = "Vorprüfung nicht bestanden"
            hinweis = "Höhe unter Sollwert"

        results.append(_ergebnis("R003", raum, limit, hoehe, status, hinweis))
    return results


def pruefe_korridore(
    models,
    ifc_paths,
    rules
):

    # Beide Prüfbedingungen kontrollieren

    for rid in ("R002", "R003"):

        matches = rules.loc[
            rules["ID"] == rid
        ]

        if len(matches) != 1:

            raise ValueError(
                f"Prüfregel {rid} fehlt "
                "oder ist mehrfach vorhanden."
            )

        regel = matches.iloc[0]

        if (
            regel["Aktiv"] != "Ja"
            or regel["Operator"] != ">="
            or regel["Einheit"] != "m"
            or not math.isfinite(
                float(regel["Grenzwert"])
            )
            or float(regel["Grenzwert"]) <= 0
        ):

            raise ValueError(
                f"Prüfregel {rid} kontrollieren."
            )

    # Grenzwert aus der Excel-Regeldatenbank

    soll_breite = float(

        rules.loc[
            rules["ID"] == "R002",
            "Grenzwert"
        ].iloc[0]
    )

    # Gemeinsame IFC-Modelle weiterverwenden

    corridor_data = get_corridor_data(

        ifc_paths,

        soll_breite=soll_breite,

        models=models
    )

    # Nur erkannte Korridore berücksichtigen

    corridor_data = [

        raum

        for raum in corridor_data

        if raum["Einstufung"] == "GANG"
    ]

    # Bereits ausgelesene Räume identifizieren

    vorhanden = {

        (str(r["Modell"]), r["GlobalId"])

        for r in corridor_data
    }

    # Räume mit fehlender Geometrie ergänzen

    for model, path in zip(
        models,
        ifc_paths
    ):

        for raum in model.by_type("IfcSpace"):

            if einstufung(raum) != "GANG":

                continue

            key = (
                str(path),
                raum.GlobalId
            )

            if key in vorhanden:

                continue

            corridor_data.append({

                "Modell": str(path),

                "Name": (
                    f"{raum.Name or ''} | "
                    f"{raum.LongName or ''}"
                ),

                "GlobalId": raum.GlobalId,

                "Geschoss": geschoss(raum),

                "X": None,
                "Y": None,
                "Z": None,

                "Einstufung": "GANG",

                "Breite": None,

                "Engstellen": None,

                "Hoehe": None

            })

    # R002 – Breite

    breite = check_corridor_width(

        corridor_data,

        rules
    )

    # R003 – Höhe

    hoehe = check_corridor_height(

        corridor_data,

        rules
    )

    # Prüfen, ob Stützeninformationen vorhanden sind

    stuetzen_vorhanden = any(

        model.by_type("IfcColumn")

        for model in models
    )

    # Gemeinsame Ergebnisstruktur

    ergebnisse = breite + hoehe

    for result in ergebnisse:

        ist_breite = (
            result["Regel"] == "R002"
        )

        result.update({

            "IFC_Klasse": "IfcSpace",

            "Prüfgruppe": "Korridorprüfung",

            "Prüfbezeichnung": (

                "Korridorbreite – Näherung"

                if ist_breite

                else "Raumhöhe – Näherung"
            ),

            "Operator": ">=",

            "Eigenschaft": (

                "CorridorWidth"

                if ist_breite

                else "SpaceHeight"
            ),

            "Bemerkung": (

                "Geometrische Breitennäherung; "
                "nutzbare Breite nicht bestätigt."

                if ist_breite

                else

                "Raumhöhe, nicht freie Durchgangshöhe. "
                "Unterzüge und Installationen "
                "noch nicht berücksichtigt."
            )

        })

        if ist_breite and not stuetzen_vorhanden:

            result["Bemerkung"] += (
                " Keine Stützenobjekte "
                "in den geladenen IFC-Modellen."
            )

            if (
                result["Vorprüfung"]
                == "Vorprüfung bestanden"
            ):

                result["Vorprüfung"] = (
                    "Nicht prüfbar"
                )

    # ======================================
    # GESAMTSTATUS JE RAUM
    # ======================================

    gruppen = {}

    for result in ergebnisse:

        key = (

            str(result["Modell"]),

            result["GlobalId"]
        )

        gruppen.setdefault(
            key, []
        ).append(result)

    for rows in gruppen.values():

        statuses = [
            r["Vorprüfung"]
            for r in rows
        ]

        if (
            "Vorprüfung nicht bestanden"
            in statuses
        ):

            gesamt = (
                "Vorprüfung nicht bestanden"
            )

        elif (
            len(rows) == 2
            and all(
                s == "Vorprüfung bestanden"
                for s in statuses
            )
        ):

            gesamt = (
                "Vorprüfung bestanden"
            )

        else:

            gesamt = "Nicht prüfbar"

        for result in rows:

            result["Gesamtvorprüfung"] = (
                gesamt
            )

    return ergebnisse
