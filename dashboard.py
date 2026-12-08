
"""Benutzeroberfläche des IFC Barrierefrei Checkers."""

import hashlib
import json
import tempfile

from pathlib import Path
from io import BytesIO

import pandas as pd
import streamlit as st

from konfiguration import load_config
from regeldatenbank.standardregeln import load_rules
from pruefsteuerung import run_checks

from darstellung.gebaeudemodell import (
    create_3d_view,
    get_storey_names
)

from regeldatenbank.regeleditor import (
    display_saved_rules,
    display_rule_editor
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
# 02 | PRÜFREGELN
# ==========================================

def display_rules(has_models):

    st.header("02 | Prüfregeln")

    # --------------------------------------
    # Vordefinierte Regeln
    # Über die gesamte Bildschirmbreite
    # --------------------------------------

    st.subheader("Vordefinierte Prüfregeln")

    door = st.checkbox(

        "R001 – Türprüfung",

        key="standard_R001"

    )

    st.caption(
        "Vorprüfung der Türgesamtbreite"
    )

    corridor = st.checkbox(

        "R002 / R003 – Korridorprüfung",

        key="standard_korridor"
    )

    st.caption(
        "Korridorbreite ≥ 1,20 m"
    )

    st.caption(
        "Raumhöhe ≥ 2,10 m"
    )

    st.caption(
        "Geometrische Vorprüfung. "
        "Tragwerksmodell für Stützen "
        "mit importieren."
    )

    st.divider()

    # --------------------------------------
    # Persönliche Regeln
    # Zweispaltige Darstellung
    # --------------------------------------

    left, right = st.columns(

        [1, 1],

        gap="large"

    )

    # Linke Spalte:
    # Gespeicherte persönliche Regeln

    with left:

        personal = display_saved_rules()

    # Rechte Spalte:
    # Neue Regeln erstellen

    with right:

        st.subheader(
            "Neue Prüfregeln hinzufügen"
        )

        direct, excel = st.tabs([

            "Direkt erstellen",

            "Excel-Import"

        ])

        with direct:

            display_rule_editor()

        with excel:

            st.caption(
                "Excel-Regelvorlage und Import "
                "werden noch integriert."
            )

    st.divider()

    # --------------------------------------
    # Gemeinsame Auswahl aller Regeln
    # --------------------------------------

    standard_ids = ["R001"] if door else []

    standard_ids = []

    if door:

        standard_ids.append("R001")

    if corridor:

        standard_ids.extend([
            "R002",
            "R003"
        ])

    count = (

        int(door)

        + int(corridor)

        + len(personal)
    )

    st.caption(
        f"{count} ausführbare Prüfregel(n) ausgewählt"
    )

    # Prüfung starten

    start = st.button(

        "Prüfung starten",

        type="primary",

        disabled=(
            not has_models
            or count == 0
        )

    )

    if not has_models:

        st.caption(
            "Bitte zuerst IFC-Dateien importieren."
        )

    elif count == 0:

        st.caption(
            "Bitte mindestens eine Prüfregel auswählen."
        )

    return standard_ids, personal, start


# ==========================================
# 03 | PRÜFERGEBNISSE
# ==========================================

def display_results(

    results,
    completed=False,
    empty_rules=()

):

    st.header("03 | Prüfergebnisse")

    if completed and empty_rules:

        st.warning(

            "Keine Ergebniszeilen für: "

            + ", ".join(empty_rules)

            + ". Keine passenden Bauteile gefunden "
              "oder Regel nicht aktiv; "
              "keine bestandene Prüfung ableiten."

        )

    if results.empty:

        st.info(

            "Keine Ergebniszeilen vorhanden."

            if completed

            else

            "Es wurde noch keine aktuelle "
            "Prüfung durchgeführt."

        )

        return

    # Kennzahlen berechnen

    total = len(results)

    passed = int(

        (
            results["Vorprüfung"]
            == "Vorprüfung bestanden"
        ).sum()

    )

    failed = int(

        (
            results["Vorprüfung"]
            == "Vorprüfung nicht bestanden"
        ).sum()

    )

    # Kennzahlen darstellen

    for col, label, value in zip(

        st.columns(4),

        [

            "Untersuchte Prüfungen",

            "Vorprüfung bestanden",

            "Vorprüfung nicht bestanden",

            "Vorprüfung nicht prüfbar"

        ],

        [

            total,

            passed,

            failed,

            total - passed - failed

        ]

    ):

        col.metric(
            label,
            value
        )

    # Anzahl unterschiedlicher Bauteile

    st.caption(

        f"{len(results[['Modell', 'GlobalId']].drop_duplicates())} "

        "unterschiedliche Bauteile; "

        "eine Zeile je Bauteil und Regel."

    )

    # Ergebnistabelle

    st.dataframe(

        results,

        hide_index=True

    )

    # Normprüfung getrennt ausweisen

    if "Normprüfung" in results:

        unknown = int(

            (
                results["Normprüfung"]
                == "Nicht prüfbar"
            ).sum()

        )

        st.caption(

            f"Abschliessende Normprüfung nicht möglich: "

            f"{unknown} von {total} Prüfungen."

        )

    st.info(

        "Die Attributprüfungen verwenden "
        "Gesamtabmessungen. "

        "Nutzbare Abmessungen und Normkonformität "
        "sind damit nicht bestätigt."

    )


# ==========================================
# 04 | 3D-GEBÄUDEMODELL
# ==========================================

def display_model(

    ifc_paths,
    results,
    model_key

):

    st.header("04 | 3D-Gebäudemodell")

    if not ifc_paths:

        st.info(
            "Bitte zuerst IFC-Modelle importieren."
        )

        return

    # Geschosse aus IFC-Modellen auslesen

    storeys = get_storey_names(
        ifc_paths
    )

    left, right = st.columns(
        [1, 4]
    )

    # --------------------------------------
    # Linker Einstellungsbereich
    # --------------------------------------

    with left:

        st.subheader("Geschosse")

        all_floors = st.checkbox(

            "Alle Geschosse anzeigen",

            value=True,

            key=f"all_{model_key}"

        )

        floor = (

            None

            if all_floors

            else st.multiselect(

                "Geschosse auswählen",

                storeys,

                key=f"floors_{model_key}"

            )

        )

        st.divider()

        st.subheader("Darstellung")

        show_building = st.checkbox(

            "Gebäude anzeigen",

            value=True,

            key=f"building_{model_key}"

        )

        st.divider()

        st.subheader("Legende")

        st.markdown(

            "🟢 Vorprüfung bestanden\n\n"

            "🔴 Vorprüfung nicht bestanden\n\n"

            "🟠 Nicht prüfbar\n\n"

            "⚪ Nicht geprüft"

        )

        st.caption(

            "Bei mehreren Regeln gilt: "
            "Rot vor Orange vor Grün. "

            "Alle Einzelresultate sind beim Bauteil "
            "und in der Tabelle sichtbar."

        )

    # --------------------------------------
    # Rechter 3D-Viewer
    # --------------------------------------

    with right:

        if floor == []:

            st.info(

                "Bitte mindestens ein "
                "Geschoss auswählen."

            )

            return

        st.caption(

            "Gebäudemodell ohne Prüfergebnisse"

            if results.empty

            else

            "Gebäudemodell mit aktuellen Prüfergebnissen"

        )

        with st.spinner(
            "3D-Gebäudemodell wird geladen..."
        ):

            fig, errors = create_3d_view(

                ifc_paths,

                results,

                show_building=show_building,

                selected_floor=floor

            )

        st.plotly_chart(fig)

        if errors:

            st.warning(

                f"{len(errors)} Geometrien konnten "
                "nicht dargestellt werden."

            )

            with st.expander("Details anzeigen"):

                st.write(errors)


# ==========================================
# 05 | EXPORT
# ==========================================

def display_export(results):

    st.header("05 | Export")

    if results.empty:

        st.info(

            "Sobald Prüfergebnisse vorhanden sind, "
            "können diese exportiert werden."

        )

        return

    buffer = BytesIO()

    results.to_excel(

        buffer,

        index=False,

        sheet_name="Pruefergebnisse"

    )

    st.download_button(

        "Prüfergebnisse als Excel herunterladen",

        buffer.getvalue(),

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

    # Standardregeln und persönliche Regeln

    standard_ids, personal, start = display_rules(

        bool(ifc_paths)

    )

    results = pd.DataFrame()

    completed = False

    empty_rules = []

    model_key = "none"

    model_names = (

        list(model_names)

        if model_names is not None

        else [

            Path(p).name

            for p in ifc_paths

        ]

    )

    # Doppelte Dateinamen unterscheiden

    if len(set(model_names)) != len(model_names):

        model_names = [

            f"{i + 1}_{name}"

            for i, name in enumerate(model_names)

        ]

    try:

        # Dateiinhalte statt temporärer
        # Dateipfade identifizieren

        model_sig = (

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

            )

        )

        model_key = hashlib.sha256(

            repr(model_sig).encode()

        ).hexdigest()[:20]

        # Prüfung nur mit Modell
        # und mindestens einer aktiven Regel

        if ifc_paths and (standard_ids or personal):

            config = load_config()

            rules_hash = (

                hashlib.sha256(

                    Path(
                        config["rules_path"]
                    ).read_bytes()

                ).hexdigest()

                if standard_ids

                else ""

            )

            # Modell- und Regelauswahl speichern

            signature = (

                model_sig,

                rules_hash,

                tuple(standard_ids),

                json.dumps(

                    personal,

                    sort_keys=True,

                    ensure_ascii=False

                )

            )

            # Alte Ergebnisse zurücksetzen

            if st.session_state.get(

                "check_signature"

            ) != signature:

                st.session_state["check_results"] = None

                st.session_state["check_signature"] = (
                    signature
                )

            # ----------------------------------
            # Neue Prüfung starten
            # ----------------------------------

            if start:

                st.session_state["check_results"] = None

                with st.spinner(
                    "IFC-Modelle werden geprüft..."
                ):

                    frames = []

                    # Vordefinierte Regeln einlesen

                    if standard_ids:

                        rules = load_rules(

                            config["rules_path"]

                        )

                        selected = rules[

                            rules["ID"].isin(
                                standard_ids
                            )

                        ].copy()

                        missing = (

                            set(standard_ids)

                            - set(selected["ID"])

                        )

                        if missing:

                            raise ValueError(

                                f"Prüfregeln fehlen: "
                                f"{missing}"

                            )

                        frames.append(selected)

                    # Persönliche Regeln übernehmen

                    if personal:

                        frames.append(

                            pd.DataFrame(personal)

                        )

                    # Alle ausgewählten Regeln
                    # zusammenführen

                    selected_rules = pd.concat(

                        frames,

                        ignore_index=True,

                        sort=False

                    )

                    # Prüfsteuerung aufrufen

                    new_results = run_checks(

                        ifc_paths,

                        selected_rules

                    )

                    # Modellnamen zuordnen

                    if not new_results.empty:

                        path_to_name = {

                            str(Path(p).resolve()): name

                            for p, name in zip(

                                ifc_paths,

                                model_names

                            )

                        }

                        new_results["Modell"] = (

                            new_results["Modell"]

                            .map(

                                lambda p:

                                path_to_name.get(

                                    str(Path(p).resolve())

                                )

                            )

                        )

                        if new_results["Modell"].isna().any():

                            raise ValueError(

                                "Modellzuordnung "
                                "fehlgeschlagen."

                            )

                    st.session_state["check_results"] = (
                        new_results
                    )

            # Aktuelle Prüfergebnisse übernehmen

            saved = st.session_state.get(
                "check_results"
            )

            if saved is not None:

                results = saved.copy()

                completed = True

                selected_ids = (

                    standard_ids

                    + [

                        r["ID"]

                        for r in personal

                    ]

                )

                found = (

                    set(results["Regel"])

                    if "Regel" in results

                    else set()

                )

                empty_rules = [

                    rid

                    for rid in selected_ids

                    if rid not in found

                ]

                st.success(

                    f"Prüflauf abgeschlossen: "

                    f"{len(results)} Ergebnisse."

                )

        else:

            st.session_state["check_results"] = None

            st.session_state["check_signature"] = None

    except Exception as error:

        st.session_state["check_results"] = None

        results = pd.DataFrame()

        completed = False

        st.error(

            f"Fehler bei der Prüfberechnung: {error}"

        )

    st.divider()

    # --------------------------------------
    # Prüfergebnisse anzeigen
    # --------------------------------------

    display_results(

        results,

        completed,

        empty_rules

    )

    st.divider()

    # --------------------------------------
    # Modellzuordnung für 3D-Viewer
    # --------------------------------------

    viewer_results = results.copy()

    if not viewer_results.empty:

        viewer_results["Modell"] = (

            viewer_results["Modell"]

            .map(

                dict(

                    zip(

                        model_names,

                        ifc_paths

                    )

                )

            )

        )

    # --------------------------------------
    # Gebäudemodell anzeigen
    # --------------------------------------

    try:

        display_model(

            ifc_paths,

            viewer_results,

            model_key

        )

    except Exception as error:

        st.error(

            f"Fehler bei der Modelldarstellung: {error}"

        )

    st.divider()

    # --------------------------------------
    # Ergebnisse exportieren
    # --------------------------------------

    display_export(results)


# ==========================================
# 01 | IFC-IMPORT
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

    uploaded = st.file_uploader(

        "IFC-Dateien auswählen",

        type=["ifc"],

        accept_multiple_files=True

    )

    if not uploaded:

        st.info(

            "Bitte mindestens eine IFC-Datei hochladen."

        )

        display_dashboard([])

    else:

        st.success(

            f"{len(uploaded)} IFC-Datei(en) hochgeladen."

        )

        st.dataframe(

            pd.DataFrame([

                {

                    "Dateiname": f.name,

                    "Dateigrösse (MB)": round(

                        f.size / 1024**2,

                        2

                    )

                }

                for f in uploaded

            ]),

            hide_index=True

        )

        # Temporäre IFC-Dateien erstellen

        with tempfile.TemporaryDirectory() as tmp:

            paths = []

            for i, f in enumerate(

                uploaded,

                start=1

            ):

                path = (

                    Path(tmp)

                    / f"modell_{i}.ifc"

                )

                path.write_bytes(

                    f.getvalue()

                )

                paths.append(str(path))

            display_dashboard(

                paths,

                model_names=[

                    f.name

                    for f in uploaded

                ]

            )


# ==========================================
# MÖGLICHKEIT B – TESTMODELL
# ==========================================

else:

    config = load_config()

    alle_pfade = list(dict.fromkeys(

        config["ifc_paths"]

        + config.get(
            "korridor_ifc_paths",
            []
        )
    ))

    paths = [

        p for p in alle_pfade

        if Path(p).is_file()
    ]

    fehlende_modelle = [

        p for p in alle_pfade

        if not Path(p).is_file()
    ]

    if fehlende_modelle:

        st.warning(

            "Folgende Testmodelle fehlen: "

            + ", ".join(fehlende_modelle)
        )

    st.success(

        "Das bisherige Testmodell wird verwendet."

    )

    st.dataframe(

        pd.DataFrame({

            "IFC-Dateien": [

                Path(p).name

                for p in paths

            ]

        }),

        hide_index=True

    )

    display_dashboard(

        paths,

        test_mode=True

    )
