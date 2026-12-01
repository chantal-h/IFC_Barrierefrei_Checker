import ifcopenshell
from ifcopenshell.util.unit import calculate_unit_scale
from ifcopenshell.util.element import get_psets


# 1. IFC-Modelle einlesen

def load_ifc_models(ifc_paths):

    models = []

    for ifc_path in ifc_paths:

        model = ifcopenshell.open(ifc_path)
        models.append(model)

        print(f"IFC geladen: {ifc_path}")

    return models


# 2. Vorhandene Bauteile zählen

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


# 3. Türeigenschaften auslesen

def analyse_doors(model):

    doors = model.by_type("IfcDoor")
    unit_scale = calculate_unit_scale(model)

    print("\n--- Türanalyse ---")
    print("Anzahl Türen:", len(doors))

    for number, door in enumerate(doors, start=1):

        print("\n------------------------------")
        print("Tür Nummer:", number)
        print("Name:", door.Name)
        print("GlobalId:", door.GlobalId)

        if door.OverallWidth is not None:
            width = door.OverallWidth * unit_scale
            print(f"Gesamtbreite: {width:.3f} m")
        else:
            print("Gesamtbreite: nicht vorhanden")

        if door.OverallHeight is not None:
            height = door.OverallHeight * unit_scale
            print(f"Gesamthöhe: {height:.3f} m")
        else:
            print("Gesamthöhe: nicht vorhanden")

        print("Weitere Eigenschaften:")

        for pset_name, properties in get_psets(door).items():

            print(pset_name)

            for name, value in properties.items():
                print(f"  {name}: {value}")

# 4. Türdaten für die automatische Prüfung sammeln

def get_door_data(model, ifc_path):

    door_data = []
    unit_scale = calculate_unit_scale(model)

    for door in model.by_type("IfcDoor"):

        width = None

        if door.OverallWidth is not None:
            width = door.OverallWidth * unit_scale

        door_data.append({
            "Modell": ifc_path,
            "Name": door.Name,
            "GlobalId": door.GlobalId,
            "Gesamtbreite": width
        })

    return door_data