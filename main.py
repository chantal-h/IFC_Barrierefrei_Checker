import pandas as pd

from config import load_config
from ifc_reader import load_ifc_models, analyse_ifc, get_door_data
from rules import load_rules
from checker import check_door_width
from results import export_results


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

    print("\n--- Prüfergebnisse R001 ---")

    if results:

        results_table = pd.DataFrame(results)

        print(results_table[[
            "Bauteil",
            "Sollwert",
            "Gesamtbreite",
            "Vorprüfung"
        ]].to_string(index=False))

        export_results(results, config["output_path"])

    else:
        print("Keine Türprüfungen durchgeführt.")


if __name__ == "__main__":
    main()