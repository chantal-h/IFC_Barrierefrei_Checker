import ifcopenshell
from ifcopenshell.util.unit import calculate_unit_scale
from ifcopenshell.util.element import get_psets
from ifcopenshell.util.element import get_container
from ifcopenshell.util.placement import get_local_placement
import ifcopenshell.geom
from ifcopenshell.util.shape import get_vertices
from ifcopenshell.util.element import get_aggregate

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

        # Gesamtbreite auslesen
        width = None

        if door.OverallWidth is not None:
            width = door.OverallWidth * unit_scale

        # Geschoss ermitteln
        storey = get_container(
            door,
            ifc_class="IfcBuildingStorey"
        )

        if storey is not None:
            storey_name = storey.Name or "Ohne Bezeichnung"
        else:
            storey_name = "Nicht zugeordnet"

        # Position der Tür ermitteln
        x = None
        y = None
        z = None

        if (
            door.ObjectPlacement is not None
            and door.ObjectPlacement.is_a("IfcLocalPlacement")
        ):

            matrix = get_local_placement(
                door.ObjectPlacement
            )

            x = round(float(matrix[0, 3]) * unit_scale, 3)
            y = round(float(matrix[1, 3]) * unit_scale, 3)
            z = round(float(matrix[2, 3]) * unit_scale, 3)

        # Informationen zusammenstellen
        door_data.append({
            "Modell": ifc_path,
            "Name": door.Name,
            "GlobalId": door.GlobalId,
            "Geschoss": storey_name,
            "Gesamtbreite": width,
            "X": x,
            "Y": y,
            "Z": z
        })

    return door_data

# 5. Raumgeometrien und Geschosse auslesen

def get_room_data(models):

    room_data = []

    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    for model in models:

        for room in model.by_type("IfcSpace"):

            try:

                shape = ifcopenshell.geom.create_shape(
                    settings, room
                )

                vertices = get_vertices(shape.geometry)

                minimum = vertices.min(axis=0)
                maximum = vertices.max(axis=0)

                # Geschoss über die Gebäudestruktur suchen
                storey = get_aggregate(room)

                while storey is not None:
                    if storey.is_a("IfcBuildingStorey"):
                        break

                    storey = get_aggregate(storey)

                storey_name = None

                if storey is not None:
                    storey_name = storey.Name

                room_data.append({
                    "Raumnummer": room.Name,
                    "Raumname": room.LongName,
                    "GlobalId": room.GlobalId,
                    "Geschoss": storey_name,
                    "X_min": minimum[0],
                    "X_max": maximum[0],
                    "Y_min": minimum[1],
                    "Y_max": maximum[1],
                    "Z_min": minimum[2],
                    "Z_max": maximum[2]
                })

            except Exception as error:

                print(f"Raum {room.Name} nicht auslesbar: {error}")

    return room_data

# 6. Mögliche Räume auf demselben Geschoss ermitteln

def find_nearby_rooms(door, room_data):

    candidates = []

    x = door["X"]
    y = door["Y"]
    z = door["Z"]

    if x is None or y is None or z is None:
        return candidates

    for room in room_data:

        # Nur Räume auf demselben Geschoss prüfen
        if room["Geschoss"] != door["Geschoss"]:
            continue

        dx = max(
            room["X_min"] - x,
            0,
            x - room["X_max"]
        )

        dy = max(
            room["Y_min"] - y,
            0,
            y - room["Y_max"]
        )

        dz = max(
            room["Z_min"] - z,
            0,
            z - room["Z_max"]
        )

        distance = (dx**2 + dy**2 + dz**2)**0.5

        # Nur Räume im näheren Umfeld berücksichtigen
        if distance <= 0.50:

            candidates.append({
                "Raumnummer": room["Raumnummer"],
                "Raumname": room["Raumname"],
                "Geschoss": room["Geschoss"],
                "Abstand": round(float(distance), 3)
            })

    candidates.sort(key=lambda room: room["Abstand"])

    return candidates[:3]