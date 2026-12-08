import streamlit as st
import pandas as pd
from pathlib import Path
from io import BytesIO
import tempfile

from config import load_config

from viewer_3d import (
    create_3d_view,
    get_storey_names
)


# ==========================================
# EINSTELLUNGEN
# ==========================================

st.set_page_config(
    page_title="IFC Barrierefrei Checker",
    layout="wide"
)

st.title("IFC Barrierefrei Checker")

st.caption(
    "Automatisierte Prüfung von IFC-Gebäudemodellen"
)


# ==========================================
# 2. PRÜFREGELN
# ==========================================

def display_rules():

    st.header("02 | Prüfregeln")

    st.subheader("Vordefinierte Prüfregeln")

    col1, col2 = st.columns(2)

    with col1:

        door_check = st.checkbox(
            "R001 – Türprüfung",
            value=False
        )

        st.caption(
            "Vorprüfung der Türbreite"
        )

    with col2:

        st.checkbox(
            "R002 / R003 – Korridorprüfung",
            value=False,
            disabled=True
        )

        st.caption(
            "Wird aktuell entwickelt"
        )

    st.divider()

    # Persönliche Regeldatenbank

    st.subheader("Meine Regeldatenbank")

    st.info(
        "Hier können zukünftig eigene Prüfregeln "
        "gespeichert, bearbeitet und wiederverwendet werden."
    )

    # Neue Regeln erstellen

    st.subheader("Neue Prüfregeln hinzufügen")

    tab1, tab2 = st.tabs([
        "Direkt erstellen",
        "Excel-Import"
    ])

    with tab1:

        st.caption(
            "Hier entsteht das Formular zur "
            "individuellen Regelerstellung."
        )

    with tab2:

        st.caption(
            "Hier kann zukünftig eine Excel-Vorlage "
            "heruntergeladen, ausgefüllt und "
            "wieder hochgeladen werden."
        )

    st.divider()

    st.button(
        "Prüfung starten",
        type="primary",
        disabled=True
    )

    st.caption(
        "Die direkte Verbindung zur Prüfberechnung "
        "wird im nächsten Schritt integriert."
    )

    return door_check


# ==========================================
# 3. PRÜFERGEBNISSE
# ==========================================

def display_results(results):

    st.header("03 | Prüfergebnisse")

    if results.empty:

        st.info(
            "Es liegen noch keine Prüfergebnisse vor."
        )

        return

    total = len(results)

    passed = (
        results["Vorprüfung"]
        == "Vorprüfung bestanden"
    ).sum()

    failed = (
        results["Vorprüfung"]
        == "Vorprüfung nicht bestanden"
    ).sum()

    unknown = total - passed - failed

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Untersuchte Prüfungen",
        total
    )

    col2.metric(
        "Vorprüfung bestanden",
        int(passed)
    )

    col3.metric(
        "Vorprüfung nicht bestanden",
        int(failed)
    )

    col4.metric(
        "Vorprüfung nicht prüfbar",
        int(unknown)
    )

    st.dataframe(
        results,
        hide_index=True
    )

    st.info(
        "Die aktuelle Türprüfung basiert auf der "
        "Gesamtbreite. Die nutzbare Durchgangsbreite "
        "ist noch nicht bestätigt."
    )


# ==========================================
# 4. 3D-GEBÄUDEMODELL
# ==========================================

def display_model(ifc_paths, results):

    st.header("04 | 3D-Gebäudemodell")

    if not ifc_paths:

        st.info(
            "Bitte zuerst IFC-Modelle importieren."
        )

        return

    # Linker und rechter Bereich

    settings_col, viewer_col = st.columns([1, 4])

    with settings_col:

        st.subheader("Geschosse")

        storeys = get_storey_names(ifc_paths)

        all_floors = st.checkbox(
            "Alle Geschosse anzeigen",
            value=True
        )

        if all_floors:

            selected_floor = None

        else:

            selected_floor = st.multiselect(
                "Geschosse auswählen",
                options=storeys
            )

        st.divider()

        st.subheader("Darstellung")

        show_building = st.checkbox(
            "Gebäude anzeigen",
            value=True
        )

        st.divider()

        st.subheader("Legende")

        st.markdown("🟢 Vorprüfung bestanden")
        st.markdown("🔴 Vorprüfung nicht bestanden")
        st.markdown("🟠 Nicht prüfbar")
        st.markdown("⚪ Nicht geprüft")

    with viewer_col:

        if selected_floor == []:

            st.info(
                "Bitte mindestens ein Geschoss auswählen."
            )

            return

        if results.empty:

            st.caption(
                "Gebäudemodell ohne Prüfergebnisse"
            )

        else:

            st.caption(
                "Gebäudemodell mit Prüfergebnissen"
            )

        with st.spinner(
            "3D-Gebäudemodell wird geladen..."
        ):

            fig, geometry_errors = create_3d_view(
                ifc_paths,
                results,
                show_building=show_building,
                selected_floor=selected_floor
            )

        st.plotly_chart(fig)

        if geometry_errors:

            st.warning(
                f"{len(geometry_errors)} "
                "Bauteilgeometrien konnten "
                "nicht dargestellt werden."
            )

            with st.expander("Details anzeigen"):

                st.write(geometry_errors)


# ==========================================
# 5. EXPORT
# ==========================================

def display_export(results):

    st.header("05 | Export")

    if results.empty:

        st.info(
            "Sobald Prüfergebnisse vorhanden sind, "
            "können diese exportiert werden."
        )

        return

    # Excel-Datei im Arbeitsspeicher erstellen

    excel_buffer = BytesIO()

    results.to_excel(
        excel_buffer,
        index=False,
        sheet_name="Pruefergebnisse"
    )

    st.download_button(
        label="Prüfergebnisse als Excel herunterladen",
        data=excel_buffer.getvalue(),
        file_name="Bisherige_Pruefergebnisse.xlsx",
        mime=(
            "application/vnd.openxmlformats-"
            "officedocument.spreadsheetml.sheet"
        )
    )


# ==========================================
# GEMEINSAMER DASHBOARD-ABLAUF
# ==========================================

def display_dashboard(
    ifc_paths,
    test_mode=False,
    config=None
):

    st.divider()

    # Prüfregeln auswählen

    door_check = display_rules()

    results = pd.DataFrame()

    # Bisherige Prüfergebnisse nur
    # beim Testmodell anzeigen

    if test_mode and door_check:

        with st.expander(
            "Gespeicherte Testergebnisse"
        ):

            show_previous = st.checkbox(
                "Bisherige Prüfergebnisse anzeigen",
                value=False
            )

            if show_previous:

                output_path = Path(
                    config["output_path"]
                )

                if output_path.exists():

                    previous = pd.read_excel(
                        output_path
                    )

                    results = previous[
                        previous["Regel"] == "R001"
                    ].copy()

                    st.warning(
                        "Gespeicherter Prüfstand. "
                        "Es wurde keine neue Prüfung "
                        "durchgeführt. Die Ergebnisse "
                        "müssen zum Testmodell passen."
                    )

                else:

                    st.warning(
                        "Keine gespeicherten "
                        "Prüfergebnisse vorhanden."
                    )

    st.divider()

    display_results(results)

    st.divider()

    try:

        display_model(ifc_paths, results)

    except Exception as error:

        st.error(
            f"Fehler bei der Modelldarstellung: {error}"
        )

    st.divider()

    display_export(results)


# ==========================================
# 1. IFC-IMPORT
# ==========================================

st.header("01 | IFC-Import")

mode = st.radio(
    "Datengrundlage auswählen",
    [
        "Eigene IFC-Dateien hochladen",
        "Bisheriges Testmodell verwenden"
    ]
)


# Eigene IFC-Dateien hochladen

if mode == "Eigene IFC-Dateien hochladen":

    uploaded_files = st.file_uploader(
        "IFC-Dateien auswählen",
        type=["ifc"],
        accept_multiple_files=True
    )

    if not uploaded_files:

        st.info(
            "Bitte mindestens eine IFC-Datei hochladen."
        )

        display_dashboard([])

    else:

        st.success(
            f"{len(uploaded_files)} "
            "IFC-Datei(en) hochgeladen."
        )

        file_data = []

        for uploaded_file in uploaded_files:

            file_data.append({

                "Dateiname": uploaded_file.name,

                "Dateigrösse (MB)": round(
                    uploaded_file.size / 1024**2,
                    2
                )

            })

        st.dataframe(
            pd.DataFrame(file_data),
            hide_index=True
        )

        # Temporäre IFC-Dateien erstellen

        with tempfile.TemporaryDirectory() as temp_dir:

            ifc_paths = []

            for index, uploaded_file in enumerate(
                uploaded_files,
                start=1
            ):

                file_path = (
                    Path(temp_dir)
                    / f"modell_{index}.ifc"
                )

                file_path.write_bytes(
                    uploaded_file.getvalue()
                )

                ifc_paths.append(str(file_path))

            display_dashboard(ifc_paths)


# Bisheriges Testmodell verwenden

else:

    config = load_config()

    ifc_paths = config["ifc_paths"]

    st.success(
        "Das bisherige Testmodell wird verwendet."
    )

    st.dataframe(
        pd.DataFrame({
            "IFC-Dateien": [
                Path(path).name
                for path in ifc_paths
            ]
        }),
        hide_index=True
    )

    display_dashboard(
        ifc_paths,
        test_mode=True,
        config=config
    )