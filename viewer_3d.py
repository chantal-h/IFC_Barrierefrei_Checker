import ifcopenshell
import ifcopenshell.geom
import plotly.graph_objects as go
import numpy as np

from ifcopenshell.util.shape import get_vertices, get_faces


# 1. Interaktiven 3D-Viewer erstellen

def create_3d_view(ifc_paths, results, show_building=True):

    fig = go.Figure()

    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    colors = {
        "Vorprüfung bestanden": "#2E9D57",
        "Vorprüfung nicht bestanden": "#D93636",
        "Nicht prüfbar": "#E8A020"
    }

    result_lookup = {}
    geometry_errors = []
    door_count = 0

    # Prüfergebnisse den Bauteilen zuordnen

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
                geometry_errors
            )

        # Türen darstellen und einfärben

        for door in doors:

            key = (
                str(ifc_path).replace("\\", "/"),
                door.GlobalId
            )

            result = result_lookup.get(key)

            status = "Nicht geprüft"
            color = "#B0B0B0"

            description = (
                f"{door.Name}<br>"
                f"GlobalId: {door.GlobalId}<br>"
                f"Status: Nicht geprüft"
            )

            if result is not None:

                status = result["Vorprüfung"]
                color = colors.get(status, "#E8A020")

                description = (
                    f"{door.Name}<br>"
                    f"Geschoss: {result['Geschoss']}<br>"
                    f"Sollwert: {result['Sollwert']} m<br>"
                    f"Gesamtbreite: "
                    f"{result['Gesamtbreite']} m<br>"
                    f"Status: {status}<br>"
                    f"GlobalId: {door.GlobalId}"
                )

            try:

                shape = ifcopenshell.geom.create_shape(
                    settings, door
                )

                vertices = get_vertices(shape.geometry)
                faces = get_faces(shape.geometry)

                if len(vertices) == 0 or len(faces) == 0:
                    raise ValueError("Keine Geometrie vorhanden")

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

                # Zusätzliche farbige Markierung

                if status in colors:

                    x = float(
                        (vertices[:, 0].min()
                         + vertices[:, 0].max()) / 2
                    )

                    y = float(
                        (vertices[:, 1].min()
                         + vertices[:, 1].max()) / 2
                    )

                    z = float(vertices[:, 2].max()) + 0.35

                    marker_size = 5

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

    # Gebäude zuerst, geprüfte Bauteile danach

    building_traces = [
        trace for trace in fig.data
        if trace.name == "Gebäude"
    ]

    other_traces = [
        trace for trace in fig.data
        if trace.name != "Gebäude"
    ]

    fig.data = tuple(building_traces + other_traces)

    print("Dargestellte Türen:", door_count)

    # Einstellungen der 3D-Ansicht

    fig.update_layout(
        height=750,
        scene=dict(
            aspectmode="data",
            xaxis_title="X (m)",
            yaxis_title="Y (m)",
            zaxis_title="Z (m)"
        ),
        margin=dict(l=0, r=0, t=0, b=0)
    )

    return fig, geometry_errors


# 2. Gebäudegeometrie als Hintergrund darstellen

def add_building_geometry(
    fig, model, settings, geometry_errors
):

    all_vertices = []
    all_faces = []

    offset = 0

    for element in model.by_type("IfcElement"):

        # Türen separat darstellen

        if element.is_a("IfcDoor"):
            continue

        if element.is_a("IfcFeatureElement"):
            continue

        if element.is_a("IfcVirtualElement"):
            continue

        if element.Representation is None:
            continue

        try:

            shape = ifcopenshell.geom.create_shape(
                settings, element
            )

            vertices = get_vertices(shape.geometry)
            faces = get_faces(shape.geometry)

            if len(vertices) == 0 or len(faces) == 0:
                continue

            all_vertices.append(vertices.copy())
            all_faces.append(faces.copy() + offset)

            offset += len(vertices)

        except Exception as error:

            geometry_errors.append(
                f"{element.GlobalId}: {error}"
            )

    if all_vertices and all_faces:

        vertices = np.vstack(all_vertices)
        faces = np.vstack(all_faces)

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
