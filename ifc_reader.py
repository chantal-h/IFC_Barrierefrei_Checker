import ifcopenshell


def load_ifc_models(ifc_paths):

    models = []

    for ifc_path in ifc_paths:

        model = ifcopenshell.open(ifc_path)

        models.append(model)

        print(f"IFC geladen: {ifc_path}")

    return models