import pandas as pd

from konfiguration import load_config
from ifc_daten.bauteildaten import load_ifc_models, analyse_ifc, get_door_data
from regeldatenbank.standardregeln import load_rules
from pruefmethoden.tueren import check_door_width
from darstellung.excel_export import export_results
from ifc_daten.bauteildaten import get_room_data, find_nearby_rooms


def main():

    config = load_config()
    print("Config geladen")

    models = load_ifc_models(config["ifc_paths"])
    print(f"Anzahl geladener IFC-Modelle: {len(models)}")

    rules = load_rules(config["rules_path"])
    print("Excel-Prüfregeln geladen")

    all_doors = []

    for model, ifc_path in zip(models, config["ifc_paths"]):

        analyse_ifc(model, ifc_path)

        door_data = get_door_data(model, ifc_path)

        all_doors.extend(door_data)

    results = check_door_width(all_doors, rules)

    room_data = get_room_data(models)

    room_data = get_room_data(models)

    print("\nAnzahl ausgelesener Räume:", len(room_data))

    print("\n--- Raumzuordnung der Problemstellen ---")

    for result in results:

        result["Raumkandidaten"] = ""
        result["Raumzuordnung"] = "Nicht untersucht"

        if result["Vorprüfung"] == "Vorprüfung nicht bestanden":

            nearby_rooms = find_nearby_rooms(
                result, room_data
            )

            if nearby_rooms:

                room_names = []

                for room in nearby_rooms:

                    room_names.append(
                        f"{room['Raumnummer']} - {room['Raumname']}"
                    )

                result["Raumkandidaten"] = " | ".join(room_names)

                result["Raumzuordnung"] = "Geometrisch vermutet"

            else:

                result["Raumzuordnung"] = "Keine Räume gefunden"

            print("\nProblemstelle:", result["Bauteil"])
            print("Geschoss:", result["Geschoss"])
            print("Raumkandidaten:", result["Raumkandidaten"])

    print("\n--- Prüfergebnisse R001 ---")

    if results:

        results_table = pd.DataFrame(results)

        print(results_table[[
            "Bauteil",
            "Geschoss",
            "X",
            "Y",
            "Z",
            "Sollwert",
            "Gesamtbreite",
            "Vorprüfung"
        ]].to_string(index=False))

        export_results(results, config["output_path"])

    else:
        print("Keine Türprüfungen durchgeführt.")


if __name__ == "__main__":
    main()