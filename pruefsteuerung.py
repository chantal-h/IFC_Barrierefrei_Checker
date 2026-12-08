
"""Verbindet die Regelauswahl mit den verfügbaren Prüfmethoden."""

import pandas as pd

from ifc_reader import (
    load_ifc_models,
    get_door_data,
    get_room_data,
    find_nearby_rooms
)

from checker import check_door_width

from regeldatenbank.pruefung import (
    pruefe_eigene_regel
)


def run_checks(ifc_paths, selected_rules):

    if selected_rules.empty:

        return pd.DataFrame()

    ids = selected_rules["ID"].astype(str)

    if ids.duplicated().any():

        raise ValueError("Doppelte Regel-IDs.")

    unsupported = [
        i for i in ids
        if i != "R001" and not i.startswith("E")
    ]

    if unsupported:

        raise ValueError(
            f"Noch nicht unterstützte Regeln: {unsupported}"
        )

    models = load_ifc_models(ifc_paths)

    if len(models) != len(ifc_paths):

        raise ValueError(
            "Nicht alle IFC-Modelle konnten geladen werden."
        )

    all_results = []

    # ======================================
    # R001 – VORDEFINIERTE TÜRPRÜFUNG
    # ======================================

    if "R001" in ids.values:

        all_doors = []

        for model, path in zip(models, ifc_paths):

            all_doors.extend(
                get_door_data(model, path)
            )

        standard = selected_rules.loc[
            ids == "R001"
        ].copy()

        door_results = check_door_width(
            all_doors,
            standard
        )

        room_data = (

            get_room_data(models)

            if any(
                r["Vorprüfung"]
                == "Vorprüfung nicht bestanden"
                for r in door_results
            )

            else []

        )

        for result in door_results:

            result["Raumkandidaten"] = ""

            result["Raumzuordnung"] = (
                "Nicht untersucht"
            )

            if (
                result["Vorprüfung"]
                == "Vorprüfung nicht bestanden"
            ):

                candidates = find_nearby_rooms(
                    result,
                    room_data
                )

                if candidates:

                    result["Raumkandidaten"] = " | ".join(
                        f"{r.get('Raumnummer', '')} - "
                        f"{r.get('Raumname', '')}"
                        for r in candidates
                    )

                    result["Raumzuordnung"] = (
                        "Geometrisch vermutet"
                    )

                else:

                    result["Raumzuordnung"] = (
                        "Keine Raumkandidaten gefunden"
                    )

            result.update({

                "IFC_Klasse": "IfcDoor",

                "Prüfbezeichnung": "Türbreite",

                "Istwert": result["Gesamtbreite"],

                "Operator": ">=",

                "Eigenschaft": "OverallWidth",

                "Bemerkung": (
                    "Vorprüfung anhand der Gesamtbreite. "
                    "Nutzbare Durchgangsbreite "
                    "nicht bestätigt."
                )

            })

        all_results.extend(door_results)

    # ======================================
    # PERSÖNLICHE PRÜFREGELN
    # ======================================

    for regel in selected_rules.loc[
        ids.str.startswith("E")
    ].to_dict("records"):

        all_results.extend(

            pruefe_eigene_regel(
                models,
                ifc_paths,
                regel
            )

        )

    # ======================================
    # R002 / R003 – KORRIDORPRÜFUNG
    # ======================================

    # Wird später gemeinsam mit Pascale
    # angebunden.

    # ======================================
    # GEMEINSAME ERGEBNISSE
    # ======================================

    return pd.DataFrame(all_results)
