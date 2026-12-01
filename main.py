from config import load_config
from ifc_reader import load_ifc_models, analyse_ifc
from rules import load_rules


def main():

    config = load_config()
    print("Config geladen")

    models = load_ifc_models(config["ifc_paths"])

    print(f"Anzahl geladener IFC-Modelle: {len(models)}")

    rules = load_rules(config["rules_path"])
    print("Excel-Prüfregeln geladen")

    print(rules)

    for model, ifc_path in zip(models, config["ifc_paths"]):

        analyse_ifc(model, ifc_path)


if __name__ == "__main__":
    main()