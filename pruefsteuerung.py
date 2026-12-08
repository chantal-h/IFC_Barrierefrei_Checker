import pandas as pd

from ifc_reader import (
    load_ifc_models,
    get_door_data,
    get_room_data,
    find_nearby_rooms
)

from checker import check_door_width


# ==========================================
# ZENTRALE PRÜFSTEUERUNG
# ==========================================

def run_checks(ifc_paths, selected_rules):

    all_results = []

    # Ausgewählte Prüfregeln ermitteln

    selected_ids = selected_rules["ID"].tolist()

    # Kontrollieren, ob die Regeln unterstützt werden

    unsupported = set(selected_ids) - {"R001"}

    if unsupported:

        raise ValueError(
            f"Noch nicht unterstützte Regeln: {unsupported}"
        )

    # IFC-Modelle einlesen

    models = load_ifc_models(ifc_paths)

    # ======================================
    # R001 – TÜRPRÜFUNG
    # ======================================

    if "R001" in selected_ids:

        all_doors = []

        # Türen aus allen IFC-Modellen auslesen

        for model, ifc_path in zip(models, ifc_paths):

            all_doors.extend(
                get_door_data(model, ifc_path)
            )

        # Bestehende Türprüfung durchführen

        door_results = check_door_width(
            all_doors,
            selected_rules
        )

        # Nicht bestandene Vorprüfungen ermitteln

        failed_doors = [

            result for result in door_results

            if result["Vorprüfung"]
            == "Vorprüfung nicht bestanden"
        ]

        # Raumgeometrien nur bei Bedarf auslesen

        room_data = []

        if failed_doors:

            room_data = get_room_data(models)

        # Ergebnisse ergänzen

        for result in door_results:

            result["Raumkandidaten"] = ""
            result["Raumzuordnung"] = "Nicht untersucht"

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
                        f"{room.get('Raumnummer', '')} - "
                        f"{room.get('Raumname', '')}"
                        for room in candidates
                    )

                    result["Raumzuordnung"] = (
                        "Geometrisch vermutet"
                    )

                else:

                    result["Raumzuordnung"] = (
                        "Keine Raumkandidaten gefunden"
                    )

            # Allgemeine Ergebnisstruktur

            result["IFC_Klasse"] = "IfcDoor"

            result["Prüfbezeichnung"] = "Türbreite"

            result["Istwert"] = result["Gesamtbreite"]

            result["Bemerkung"] = (
                "Vorprüfung anhand der Gesamtbreite. "
                "Nutzbare Durchgangsbreite nicht bestätigt."
            )

        all_results.extend(door_results)

    # ======================================
    # R002 / R003 – KORRIDORPRÜFUNG
    # ======================================

    # Wird später gemeinsam mit Pascales
    # Prüfmethoden ergänzt.


    # ======================================
    # ERGEBNISSE ZURÜCKGEBEN
    # ======================================

    return pd.DataFrame(all_results)
