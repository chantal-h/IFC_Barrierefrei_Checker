
"""IFC-Geometrien darstellen und mehrere Prüfergebnisse
je Bauteil zusammenfassen."""

import html
import ifcopenshell
import ifcopenshell.geom
import numpy as np
import plotly.graph_objects as go

from ifcopenshell.util.shape import (
    get_vertices,
    get_faces
)

from pruefmethoden.eigene_regeln import (
    geschoss as get_element_storey
)


# ==========================================
# FARBEN DER PRÜFERGEBNISSE
# ==========================================

COLORS = {

    "Vorprüfung bestanden": "#2E9D57",

    "Vorprüfung nicht bestanden": "#D93636",

    "Nicht prüfbar": "#E8A020",

    "Nicht geprüft": "#B0B0B0"
}


# ==========================================
# GESCHOSSE AUSLESEN
# ==========================================

def storey_label(storey):

    return str(
        storey.Name
        or storey.LongName
        or storey.GlobalId
    ).strip()


def get_storey_names(ifc_paths):

    storeys = set()

    for path in ifc_paths:

        model = ifcopenshell.open(path)

        storeys.update(

            storey_label(s)

            for s in model.by_type(
                "IfcBuildingStorey"
            )

        )

    return sorted(storeys)


# ==========================================
# MEHRERE PRÜFERGEBNISSE ZUSAMMENFASSEN
# ==========================================

def combined_status(rows):

    if not rows:

        return "Nicht geprüft"

    statuses = [
        r.get("Vorprüfung")
        for r in rows
    ]

    # Rot hat höchste Priorität

    if "Vorprüfung nicht bestanden" in statuses:

        return "Vorprüfung nicht bestanden"

    # Orange hat zweite Priorität

    if any(
        s != "Vorprüfung bestanden"
        for s in statuses
    ):

        return "Nicht prüfbar"

    # Grün, wenn alle Vorprüfungen bestanden

    return "Vorprüfung bestanden"


def escape(value):

    return html.escape(str(value))


# ==========================================
# GEBÄUDEGEOMETRIE
# ==========================================

def add_building_geometry(

    fig,
    model,
    settings,
    geometry_errors,
    selected_floor=None,
    excluded_ids=None

):

    excluded_ids = excluded_ids or set()

    all_vertices = []
    all_faces = []

    offset = 0

    for element in model.by_type("IfcElement"):

        # Separat dargestellte Bauteile
        # nicht nochmals anzeigen

        if (
            element.is_a("IfcDoor")
            or element.GlobalId in excluded_ids
        ):

            continue

        if (
            element.is_a("IfcFeatureElement")
            or element.is_a("IfcVirtualElement")
        ):

            continue

        if selected_floor is not None:

            if (
                get_element_storey(element)
                not in selected_floor
            ):

                continue

        if element.Representation is None:

            continue

        try:

            shape = ifcopenshell.geom.create_shape(
                settings,
                element
            )

            vertices = get_vertices(
                shape.geometry
            ).copy()

            faces = get_faces(
                shape.geometry
            ).copy()

            if not len(vertices) or not len(faces):

                continue

            all_vertices.append(vertices)

            all_faces.append(
                faces + offset
            )

            offset += len(vertices)

        except Exception as error:

            geometry_errors.append(
                f"{element.GlobalId}: {error}"
            )

    if all_vertices and all_faces:

        v = np.vstack(all_vertices)

        f = np.vstack(all_faces)

        fig.add_trace(

            go.Mesh3d(

                x=v[:, 0],
                y=v[:, 1],
                z=v[:, 2],

                i=f[:, 0],
                j=f[:, 1],
                k=f[:, 2],

                color="#B0B0B0",

                opacity=0.05,

                name="Gebäude",

                hoverinfo="skip",

                showlegend=False

            )

        )


# ==========================================
# INTERAKTIVEN 3D-VIEWER ERSTELLEN
# ==========================================

def create_3d_view(

    ifc_paths,
    results,
    show_building=True,
    selected_floor=None

):

    if isinstance(selected_floor, str):

        selected_floor = [selected_floor]

    fig = go.Figure()

    settings = ifcopenshell.geom.settings()

    settings.set(
        "use-world-coords",
        True
    )

    errors = []

    lookup = {}

    # Alle Prüfergebnisse pro Bauteil sammeln

    for row in results.to_dict("records"):

        key = str(
            row["Modell"]
        ).replace("\\", "/")

        lookup.setdefault(
            key, {}
        ).setdefault(
            row["GlobalId"], []
        ).append(row)

    count = 0

    # IFC-Modelle durchgehen

    for path in ifc_paths:

        model = ifcopenshell.open(path)

        key = str(path).replace("\\", "/")

        checked = lookup.get(
            key,
            {}
        )

        # Türen wie bisher darstellen

        elements = {

            d.GlobalId: d

            for d in model.by_type("IfcDoor")

        }

        # Weitere geprüfte Bauteile ergänzen

        for guid in checked:

            if guid not in elements:

                try:

                    elements[guid] = model.by_guid(guid)

                except (
                    RuntimeError,
                    ValueError
                ) as error:

                    errors.append(
                        f"{guid}: geprüftes Bauteil "
                        f"nicht gefunden ({error})"
                    )

        # Gebäudehintergrund darstellen

        if show_building:

            add_building_geometry(

                fig,
                model,
                settings,
                errors,
                selected_floor,
                set(elements)

            )

        # Geprüfte Bauteile darstellen

        for guid, element in elements.items():

            if selected_floor is not None:

                if (
                    get_element_storey(element)
                    not in selected_floor
                ):

                    continue

            rows = checked.get(guid, [])

            if not show_building and not rows:

                if not element.is_a("IfcDoor"):

                    continue

            status = combined_status(rows)

            color = COLORS[status]

            # Informationen beim Darüberfahren
            # mit der Maus

            desc = (

                f"{escape(element.Name)}<br>"

                f"{escape(element.is_a())}<br>"

                f"GlobalId: {escape(guid)}<br>"

                f"Gesamtstatus der Vorprüfungen: "
                f"{escape(status)}"

            )

            # Alle Einzelprüfungen anzeigen

            for row in rows:

                ist = row.get(
                    "Istwert",
                    row.get("Gesamtbreite")
                )

                if (
                    ist is None
                    or (
                        isinstance(ist, float)
                        and not np.isfinite(ist)
                    )
                ):

                    ist = "Nicht verfügbar"

                elif isinstance(ist, (float, int)):

                    ist = f"{ist:.6g}"

                desc += (

                    f"<br><br>"

                    f"{escape(row.get('Regel', ''))} – "

                    f"{escape(row.get('Prüfbezeichnung', ''))}"

                    f"<br>Soll: "

                    f"{escape(row.get('Operator', '>='))} "

                    f"{escape(row.get('Sollwert'))} "

                    f"{escape(row.get('Einheit', ''))}"

                    f"<br>Ist: {escape(ist)} "

                    f"{escape(row.get('Einheit', ''))}"

                    f"<br>{escape(row.get('Vorprüfung'))}"

                )

            # Tatsächliche IFC-Geometrie auslesen

            try:

                shape = ifcopenshell.geom.create_shape(
                    settings,
                    element
                )

                v = get_vertices(
                    shape.geometry
                ).copy()

                f = get_faces(
                    shape.geometry
                ).copy()

                if not len(v) or not len(f):

                    raise ValueError(
                        "Keine Geometrie vorhanden"
                    )

                fig.add_trace(

                    go.Mesh3d(

                        x=v[:, 0],
                        y=v[:, 1],
                        z=v[:, 2],

                        i=f[:, 0],
                        j=f[:, 1],
                        k=f[:, 2],

                        color=color,

                        opacity=1,

                        name=status,

                        text=desc,

                        hoverinfo="text",

                        showlegend=False

                    )

                )

                count += 1

                # Zusätzliche Markierungspunkte

                if rows:

                    center = (

                        v.min(axis=0)
                        + v.max(axis=0)

                    ) / 2

                    fig.add_trace(

                        go.Scatter3d(

                            x=[float(center[0])],

                            y=[float(center[1])],

                            z=[
                                float(v[:, 2].max())
                                + 0.35
                            ],

                            mode="markers",

                            marker=dict(

                                size=(
                                    10
                                    if status ==
                                    "Vorprüfung nicht bestanden"
                                    else 5
                                ),

                                color=color,

                                opacity=1

                            ),

                            name=status,

                            text=[desc],

                            hoverinfo="text",

                            showlegend=False

                        )

                    )

            except Exception as error:

                errors.append(
                    f"{guid}: {error}"
                )

    # Gebäude zuerst, geprüfte Elemente danach

    fig.data = tuple(

        [
            t for t in fig.data
            if t.name == "Gebäude"
        ]

        +

        [
            t for t in fig.data
            if t.name != "Gebäude"
        ]

    )

    # Einstellungen der Modellansicht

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

    print(
        "Separat dargestellte Bauteile:",
        count
    )

    return fig, errors
