import ifcopenshell


def load_ifc_models(ifc_paths):

    models = []

    for ifc_path in ifc_paths:

        model = ifcopenshell.open(ifc_path)

        models.append(model)

        print(f"IFC geladen: {ifc_path}")

    return models


def analyse_ifc(model, ifc_path):

    print("\n------------------------------")
    print(f"Modell: {ifc_path}")
    print("------------------------------")

    print("Türen:", len(model.by_type("IfcDoor")))
    print("Räume:", len(model.by_type("IfcSpace")))
    print("Geschosse:", len(model.by_type("IfcBuildingStorey")))
    print("Rampen:", len(model.by_type("IfcRamp")))
    print("Rampenläufe:", len(model.by_type("IfcRampFlight")))
    print("Transporteinrichtungen:", len(model.by_type("IfcTransportElement")))
    print("Treppen:", len(model.by_type("IfcStair")))