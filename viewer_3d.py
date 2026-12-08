import ifcopenshell
import ifcopenshell.geom
import plotly.graph_objects as go
import numpy as np

from ifcopenshell.util.shape import (
    get_vertices,
    get_faces
)

from ifcopenshell.util.element import (
    get_container,
    get_aggregate
)


# ==========================================
# 1. GESCHOSSBEZEICHNUNG ERMITTELN
# ==========================================

def storey_label(storey):

    return str(
        storey.Name
        or storey.LongName
        or storey.GlobalId
    ).strip()


# ==========================================
# 2. ALLE GESCHOSSE AUS IFC AUSLESEN
# ==========================================

def get_storey_names(ifc_paths):

    storeys = set()

    for ifc_path in ifc_paths:

        model = ifcopenshell.open(ifc_path)

        for storey in model.by_type(
            "IfcBuildingStorey"
        ):

            storeys.add(
                storey_label(storey)
            )

    return sorted(storeys)


# ==========================================
# 3. GESCHOSS EINES BAUTEILS ERMITTELN
# ==========================================

def get_element_storey(element):

    current = element
    visited = set()

    while current is not None:

        if current.id() in visited:
            break

        visited.add(current.id())

        if current.is_a("IfcBuildingStorey"):

            return storey_label(current)

        storey = get_container(
            current,
            ifc_class="IfcBuildingStorey"
        )

        if storey is not None:

            return storey_label(storey)

        current = get_aggregate(current)

    return None


# ==========================================
# 4. INTERAKTIVEN 3D-VIEWER ERSTELLEN
# ==========================================

def create_3d_view(
    ifc_paths,
    results,
    show_building=True,
    selected_floor=None
):

    # Einzelne Geschosse in Liste umwandeln

    if isinstance(selected_floor, str):

        selected_floor = [selected_floor]

    fig = go.Figure()

    settings = ifcopenshell.geom.settings()

    settings.set(
        "use-world-coords",
        True
    )

    # Farben der Prüfergebnisse

    colors = {
        "Vorprüfung bestanden": "#2E9D57",
        "Vorprüfung nicht bestanden": "#D93636",
        "Nicht prüfbar": "#E8A020"
    }

    result_lookup = {}
    geometry_errors = []
    door_count = 0

    # Prüfergebnisse den IFC-Bauteilen zuordnen

    for _, result in results.iterrows():

        key = (
            str(result["Modell"]).replace("\\", "/"),
            result["GlobalId"]
        )

        result_lookup[key] = result

    # Alle IFC-Modelle einzeln durchgehen

    for ifc_path in ifc_paths:

        model = ifcopenshell.open(ifc_path)

        doors = model.by_type("IfcDoor")

        print(f"Modell: {ifc_path}")
        print(f"Gefundene Türen: {len(doors)}")

        # Gebäude im Hintergrund darstellen

        if show_building:

            add_building_geometry(
                fig,
                model,
                settings,
                geometry_errors,
                selected_floor
            )

        # Türen darstellen

        for door in doors:

            # Geschossfilter anwenden

            if selected_floor is not None:

                if get_element_storey(
                    door
                ) not in selected_floor:

                    continue

            # Prüfergebnis zuordnen

            key = (
                str(ifc_path).replace("\\", "/"),
                door.GlobalId
            )

            result = result_lookup.get(key)

            # Standarddarstellung ohne Prüfung

            status = "Nicht geprüft"
            color = "#B0B0B0"

            description = (
                f"{door.Name}<br>"
                f"GlobalId: {door.GlobalId}<br>"
                f"Status: Nicht geprüft"
            )

            # Darstellung mit Prüfergebnis

            if result is not None:

                status = result["Vorprüfung"]

                color = colors.get(
                    status,
                    "#E8A020"
                )

                description = (
                    f"{door.Name}<br>"
                    f"Geschoss: {result['Geschoss']}<br>"
                    f"Sollwert: {result['Sollwert']} m<br>"
                    f"Gesamtbreite: "
                    f"{result['Gesamtbreite']} m<br>"
                    f"Status: {status}<br>"
                    f"GlobalId: {door.GlobalId}"
                )

            # Tatsächliche IFC-Geometrie auslesen

            try:

                shape = ifcopenshell.geom.create_shape(
                    settings,
                    door
                )

                vertices = get_vertices(
                    shape.geometry
                ).copy()

                faces = get_faces(
                    shape.geometry
                ).copy()

                if len(vertices) == 0 or len(faces) == 0:

                    raise ValueError(
                        "Keine Geometrie vorhanden"
                    )

                # Tür als 3D-Flächenmodell darstellen

                fig.add_trace(
                    go.Mesh3d(
                        x=vertices[:, 0],
                        y=vertices[:, 1],
                        z=vertices[:, 2],

                        i=faces[:, 0],
                        j=faces[:, 1],
                        k=faces[:, 2],

                        color=color,
                        opacity=1,
                        name=status,
                        text=description,
                        hoverinfo="text",
                        showlegend=False
                    )
                )

                door_count += 1

                # Geprüfte Türen zusätzlich markieren

                if status in colors:

                    x = float(
                        (
                            vertices[:, 0].min()
                            + vertices[:, 0].max()
                        ) / 2
                    )

                    y = float(
                        (
                            vertices[:, 1].min()
                            + vertices[:, 1].max()
                        ) / 2
                    )

                    z = float(
                        vertices[:, 2].max()
                    ) + 0.35

                    marker_size = 5

                    # Problemstellen grösser darstellen

                    if status == "Vorprüfung nicht bestanden":

                        marker_size = 10

                    fig.add_trace(
                        go.Scatter3d(
                            x=[x],
                            y=[y],
                            z=[z],

                            mode="markers",

                            marker=dict(
                                size=marker_size,
                                color=color,
                                opacity=1
                            ),

                            name=status,
                            text=[description],
                            hoverinfo="text",
                            showlegend=False
                        )
                    )

            except Exception as error:

                geometry_errors.append(
                    f"{door.GlobalId}: {error}"
                )

    # Gebäude und geprüfte Bauteile trennen

    building_traces = [
        trace for trace in fig.data
        if trace.name == "Gebäude"
    ]

    other_traces = [
        trace for trace in fig.data
        if trace.name != "Gebäude"
    ]

    # Gebäude zuerst, geprüfte Bauteile danach

    fig.data = tuple(
        building_traces + other_traces
    )

    print(
        "Dargestellte Türen:",
        door_count
    )

    # Einstellungen der 3D-Ansicht

    fig.update_layout(

        height=750,

        scene=dict(
            aspectmode="data",
            xaxis_title="X (m)",
            yaxis_title="Y (m)",
            zaxis_title="Z (m)"
        ),

        margin=dict(
            l=0,
            r=0,
            t=0,
            b=0
        )
    )

    return fig, geometry_errors


# ==========================================
# 5. GEBÄUDEGEOMETRIE DARSTELLEN
# ==========================================

def add_building_geometry(
    fig,
    model,
    settings,
    geometry_errors,
    selected_floor=None
):

    all_vertices = []
    all_faces = []

    offset = 0

    # Alle physischen IFC-Bauteile durchgehen

    for element in model.by_type("IfcElement"):

        # Geschossfilter anwenden

        if selected_floor is not None:

            if get_element_storey(
                element
            ) not in selected_floor:

                continue

        # Türen werden separat dargestellt

        if element.is_a("IfcDoor"):
            continue

        # Öffnungen ausschliessen

        if element.is_a("IfcFeatureElement"):
            continue

        # Virtuelle Elemente ausschliessen

        if element.is_a("IfcVirtualElement"):
            continue

        # Elemente ohne Geometrie überspringen

        if element.Representation is None:
            continue

        # Geometrie auslesen

        try:

            shape = ifcopenshell.geom.create_shape(
                settings,
                element
            )

            vertices = get_vertices(
                shape.geometry
            )

            faces = get_faces(
                shape.geometry
            )

            if len(vertices) == 0 or len(faces) == 0:

                continue

            all_vertices.append(
                vertices.copy()
            )

            all_faces.append(
                faces.copy() + offset
            )

            offset += len(vertices)

        except Exception as error:

            geometry_errors.append(
                f"{element.GlobalId}: {error}"
            )

    # Einzelne Geometrien zusammenführen

    if all_vertices and all_faces:

        vertices = np.vstack(all_vertices)

        faces = np.vstack(all_faces)

        # Gebäude als transparentes Modell darstellen

        fig.add_trace(
            go.Mesh3d(

                x=vertices[:, 0],
                y=vertices[:, 1],
                z=vertices[:, 2],

                i=faces[:, 0],
                j=faces[:, 1],
                k=faces[:, 2],

                color="#B0B0B0",

                opacity=0.05,

                name="Gebäude",

                hoverinfo="skip",

                showlegend=False
            )
        )