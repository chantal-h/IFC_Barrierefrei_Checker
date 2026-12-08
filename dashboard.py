import streamlit as st
import pandas as pd
import tempfile
import hashlib

from pathlib import Path
from io import BytesIO

from config import load_config
from rules import load_rules
from pruefsteuerung import run_checks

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

def display_rules(has_models):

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
        "gespeichert, bearbeitet und "
        "wiederverwendet werden."
    )

    # Neue Prüfregeln erstellen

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

    # Ausgewählte Prüfregeln zusammenstellen

    selected_ids = []

    if door_check:

        selected_ids.append("R001")

    st.caption(
        f"{len(selected_ids)} Prüfregel(n) ausgewählt"
    )

    # Schaltfläche zum Starten der Prüfung

    start_check = st.button(
        "Prüfung starten",
        type="primary",
        disabled=(
            not has_models
            or not selected_ids
        )
    )

    if not has_models:

        st.caption(
            "Bitte zuerst IFC-Dateien importieren."
        )

    elif not selected_ids:

        st.caption(
            "Bitte mindestens eine Prüfregel auswählen."
        )

    return selected_ids, start_check


# ==========================================
# 3. PRÜFERGEBNISSE
# ==========================================

def display_results(results, check_completed=False):

    st.header("03 | Prüfergebnisse")

    if results.empty:

        if check_completed:

            st.info(
                "Die Prüfung wurde durchgeführt, "
                "es wurden jedoch keine "
                "passenden Bauteile gefunden."
            )

        else:

            st.info(
                "Es wurde noch keine aktuelle "
                "Prüfung durchgeführt."
            )

        return

    # Kennzahlen berechnen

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

    # Kennzahlen darstellen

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

    # Ergebnistabelle

    st.dataframe(
        results,
        hide_index=True
    )

    # Hinweis zur Normprüfung

    if "Normprüfung" in results.columns:

        norm_unknown = (
            results["Normprüfung"] == "Nicht prüfbar"
        ).sum()

        st.caption(
            f"Abschliessende Normprüfung nicht möglich: "
            f"{norm_unknown} von {total} Prüfungen."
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

    # Linker Einstellungsbereich
    # und rechter 3D-Viewer

    settings_col, viewer_col = st.columns([1, 4])

    with settings_col:

        st.subheader("Geschosse")

        # Geschosse aus IFC-Dateien auslesen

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

        # Gebäudedarstellung

        st.subheader("Darstellung")

        show_building = st.checkbox(
            "Gebäude anzeigen",
            value=True
        )

        st.divider()

        # Farblegende

        st.subheader("Legende")

        st.markdown(
            "🟢 Vorprüfung bestanden"
        )

        st.markdown(
            "🔴 Vorprüfung nicht bestanden"
        )

        st.markdown(
            "🟠 Nicht prüfbar"
        )

        st.markdown(
            "⚪ Nicht geprüft"
        )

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
                "Gebäudemodell mit aktuellen Prüfergebnissen"
            )

        # Interaktiven 3D-Viewer erstellen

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

        # Geometriefehler anzeigen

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

    # Download bereitstellen

    st.download_button(

        label=(
            "Prüfergebnisse als Excel herunterladen"
        ),

        data=excel_buffer.getvalue(),

        file_name="Pruefergebnisse.xlsx",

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
    model_names=None,
    test_mode=False
):

    st.divider()

    # Prüfregeln auswählen

    selected_ids, start_check = display_rules(
        bool(ifc_paths)
    )

    results = pd.DataFrame()

    check_completed = False

    # Ursprüngliche IFC-Dateinamen ermitteln

    if model_names is None:

        model_names = [

            Path(path).name

            for path in ifc_paths
        ]

    # Doppelte Dateinamen unterscheiden

    if len(set(model_names)) != len(model_names):

        model_names = [

            f"{index + 1}_{name}"

            for index, name in enumerate(model_names)
        ]

    # ======================================
    # PRÜFUNG DURCHFÜHREN
    # ======================================

    try:

        if ifc_paths and selected_ids:

            config = load_config()

            # Aktuellen Modellstand erkennen

            signature = (

                test_mode,

                tuple(

                    (
                        name,

                        hashlib.sha256(
                            Path(path).read_bytes()
                        ).hexdigest()
                    )

                    for path, name in zip(
                        ifc_paths,
                        model_names
                    )
                ),

                hashlib.sha256(
                    Path(
                        config["rules_path"]
                    ).read_bytes()
                ).hexdigest(),

                tuple(sorted(selected_ids))
            )

            # Alte Ergebnisse bei Änderungen löschen

            if st.session_state.get(
                "check_signature"
            ) != signature:

                st.session_state["check_results"] = None

                st.session_state["check_signature"] = (
                    signature
                )

            # Neue Prüfung starten

            if start_check:

                st.session_state["check_results"] = None

                with st.spinner(
                    "IFC-Modelle werden geprüft..."
                ):

                    # Regeldatenbank einlesen

                    rules = load_rules(
                        config["rules_path"]
                    )

                    # Nur ausgewählte Regeln übernehmen

                    selected_rules = rules[

                        rules["ID"].isin(
                            selected_ids
                        )

                    ].copy()

                    found_ids = set(
                        selected_rules["ID"]
                    )

                    missing_ids = (
                        set(selected_ids) - found_ids
                    )

                    if missing_ids:

                        raise ValueError(
                            f"Prüfregeln fehlen: {missing_ids}"
                        )

                    # Prüfsteuerung aufrufen

                    new_results = run_checks(
                        ifc_paths,
                        selected_rules
                    )

                    # Temporäre Dateipfade durch
                    # ursprüngliche Dateinamen ersetzen

                    if not new_results.empty:

                        path_to_name = {

                            str(
                                Path(path).resolve()
                            ): name

                            for path, name in zip(
                                ifc_paths,
                                model_names
                            )
                        }

                        new_results["Modell"] = (

                            new_results["Modell"]

                            .map(
                                lambda path:
                                path_to_name.get(
                                    str(
                                        Path(path).resolve()
                                    )
                                )
                            )
                        )

                        if new_results["Modell"].isna().any():

                            raise ValueError(
                                "Modellzuordnung fehlgeschlagen."
                            )

                    # Ergebnisse in der Sitzung speichern

                    st.session_state["check_results"] = (
                        new_results
                    )

            # Gespeicherte aktuelle Ergebnisse übernehmen

            saved_results = st.session_state.get(
                "check_results"
            )

            if saved_results is not None:

                results = saved_results.copy()

                check_completed = True

                st.success(
                    f"Prüfung abgeschlossen: "
                    f"{len(results)} Ergebnisse."
                )

        else:

            # Keine Regeln oder Modelle ausgewählt

            st.session_state["check_results"] = None

            st.session_state["check_signature"] = None

    except Exception as error:

        st.session_state["check_results"] = None

        results = pd.DataFrame()

        check_completed = False

        st.error(
            f"Fehler bei der Prüfberechnung: {error}"
        )

    st.divider()

    # ======================================
    # PRÜFERGEBNISSE DARSTELLEN
    # ======================================

    display_results(
        results,
        check_completed
    )

    st.divider()

    # ======================================
    # MODELLZUORDNUNG FÜR DEN 3D-VIEWER
    # ======================================

    viewer_results = results.copy()

    if not viewer_results.empty:

        name_to_path = dict(

            zip(
                model_names,
                ifc_paths
            )
        )

        viewer_results["Modell"] = (

            viewer_results["Modell"]

            .map(name_to_path)
        )

    # ======================================
    # 3D-GEBÄUDEMODELL DARSTELLEN
    # ======================================

    try:

        display_model(
            ifc_paths,
            viewer_results
        )

    except Exception as error:

        st.error(
            f"Fehler bei der Modelldarstellung: {error}"
        )

    st.divider()

    # ======================================
    # ERGEBNISSE EXPORTIEREN
    # ======================================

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


# ==========================================
# MÖGLICHKEIT A – EIGENE IFC-DATEIEN
# ==========================================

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

        # Hochgeladene Dateien auflisten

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

        # Temporären Dateiordner erstellen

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

                ifc_paths.append(
                    str(file_path)
                )

            # Gemeinsamen Dashboard-Ablauf starten

            display_dashboard(

                ifc_paths,

                model_names=[
                    file.name for file in uploaded_files
                ],

                test_mode=False
            )


# ==========================================
# MÖGLICHKEIT B – BISHERIGES TESTMODELL
# ==========================================

else:

    config = load_config()

    ifc_paths = config["ifc_paths"]

    st.success(
        "Das bisherige Testmodell wird verwendet."
    )

    # Vorhandene IFC-Dateien auflisten

    st.dataframe(

        pd.DataFrame({

            "IFC-Dateien": [

                Path(path).name

                for path in ifc_paths
            ]

        }),

        hide_index=True
    )

    # Gemeinsamen Dashboard-Ablauf starten

    display_dashboard(

        ifc_paths,

        test_mode=True
    )
