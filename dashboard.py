
"""Benutzeroberfläche des IFC Barrierefrei Checkers."""

# ==================================================
# IMPORTE
# ==================================================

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


# ==================================================
# DESIGN UND FARBKONZEPT
# ==================================================

FARBEN = {
    "dunkelblau": "#172D40",
    "blau": "#285E80",
    "hintergrund": "#F3F6F9",
    "weiss": "#FFFFFF",
    "rahmen": "#D6E0E8",
    "bestanden": "#2E9D57",
    "nicht_bestanden": "#D93636",
    "nicht_pruefbar": "#E8A020",
    "nicht_geprueft": "#B0B0B0"
}

st.set_page_config(
    page_title="IFC Barrierefrei Checker",
    layout="wide"
)


# ==================================================
# KOPFBEREICH DES DASHBOARDS
# ==================================================

st.markdown(
    """
<div style="
    background: linear-gradient(120deg, #172D40, #285E80);
    padding: 32px;
    border-radius: 12px;
    margin-bottom: 24px;
">
    <div style="
        color: #B8D0E0;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 2px;
    ">
        DIGITAL CONSTRUCTION · BIM
    </div>
    <h1 style="
        color: #FFFFFF;
        font-size: 34px;
        margin: 8px 0;
        padding: 0;
    ">
        IFC Barrierefrei Checker
    </h1>
    <div style="
        color: #DCE8F0;
        font-size: 16px;
    ">
        Automatisierte Vorprüfung digitaler Gebäudemodelle
        für barrierefreies Bauen
    </div>
</div>
""",
    unsafe_allow_html=True
)


# ==================================================
# GESTALTUNG DER ERGEBNISKARTEN
# ==================================================

def kennzahl_karte(label, wert, farbe):
    st.markdown(
        f"""
<div style="
    background-color: #FFFFFF;
    border: 1px solid #D6E0E8;
    border-top: 5px solid {farbe};
    border-radius: 9px;
    padding: 18px;
    min-height: 130px;
">
    <div style="
        font-size: 14px;
        color: #536779;
        font-weight: 500;
    ">
        {label}
    </div>
    <div style="
        font-size: 36px;
        font-weight: 700;
        color: #172D40;
        margin-top: 8px;
    ">
        {wert}
    </div>
</div>
""",
        unsafe_allow_html=True
    )


# ==================================================
# GRAFISCHE ERGEBNISVERTEILUNG
# ==================================================

def ergebnis_balken(total, passed, failed, unknown):

    if total == 0:
        return

    gruen = passed / total * 100
    rot = failed / total * 100
    orange = unknown / total * 100

    st.markdown(
        f"""
<div style="
    display: flex;
    height: 16px;
    border-radius: 8px;
    overflow: hidden;
    background-color: #D6E0E8;
    margin-top: 16px;
">
    <div style="
        width: {gruen}%;
        background-color: {FARBEN['bestanden']};
    "></div>
    <div style="
        width: {rot}%;
        background-color: {FARBEN['nicht_bestanden']};
    "></div>
    <div style="
        width: {orange}%;
        background-color: {FARBEN['nicht_pruefbar']};
    "></div>
</div>
""",
        unsafe_allow_html=True
    )

    st.caption(
        f"Bestanden: {gruen:.1f} %  |  "
        f"Nicht bestanden: {rot:.1f} %  |  "
        f"Nicht prüfbar: {orange:.1f} %"
    )


# ==================================================
# 02 | PRÜFUNGEN NACH SIA 500
# ==================================================

def display_rules(has_models):

    st.header("02 | Prüfungen nach SIA 500")
    st.caption(
        "Vordefinierte Vorprüfungen in Anlehnung an die SIA 500."
    )

    # Türen und Durchgänge

    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.subheader("Türen und Durchgänge")

            door = st.checkbox(
                "R001 – Türprüfung",
                key="standard_R001"
            )

            st.caption("Vorprüfung der Türgesamtbreite")
            st.caption("Grenzwert gemäss Excel-Regeldatenbank")

    # Korridore und Verkehrsflächen

    with col2:
        with st.container(border=True):
            st.subheader("Korridore und Verkehrsflächen")

            corridor = st.checkbox(
                "R002 / R003 – Korridorprüfung",
                key="standard_korridor"
            )

            st.caption("R002 – Korridorbreite ≥ 1,20 m")
            st.caption("R003 – Raumhöhe ≥ 2,10 m")
            st.caption(
                "Tragwerksmodell für Stützen mit importieren."
            )

    st.divider()

    # ==================================================
    # 03 | EIGENE PRÜFUNGEN
    # ==================================================

    st.header("03 | Eigene Prüfungen")
    st.caption(
        "Individuelle Prüfanforderungen erstellen und verwalten."
    )

    left, right = st.columns(2, gap="medium")

    # Meine Regeldatenbank

    with left:
        with st.container(border=True):
            personal = display_saved_rules()

    # Neue Prüfregeln erstellen

    with right:
        with st.container(border=True):
            st.subheader("Neue Prüfregeln")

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

    # ==================================================
    # AUSGEWÄHLTE PRÜFREGELN ZUSAMMENFÜHREN
    # ==================================================

    standard_ids = []

    if door:
        standard_ids.append("R001")

    if corridor:
        standard_ids.extend(["R002", "R003"])

    count = int(door) + int(corridor) + len(personal)

    # ==================================================
    # GEMEINSAME PRÜFUNG STARTEN
    # ==================================================

    with st.container(border=True):
        left, right = st.columns([3, 1])

        with left:
            st.markdown("**Prüfung ausführen**")
            st.caption(
                f"{count} Prüfregel(n) bzw. Prüfgruppen ausgewählt"
            )

            if not has_models:
                st.caption("Bitte zuerst IFC-Dateien importieren.")

            elif count == 0:
                st.caption("Bitte mindestens eine Prüfregel auswählen.")

        with right:
            start = st.button(
                "Prüfung starten",
                type="primary",
                disabled=(not has_models or count == 0)
            )

    return standard_ids, personal, start

# ==================================================
# 03 | PRÜFERGEBNISSE
# ==================================================

def display_results(results, completed=False, empty_rules=()):

    st.header("04 | Prüfergebnisse")
    st.caption(
        "Übersicht der untersuchten Bauteile und ihrer Vorprüfungen."
    )

    # --------------------------------------------------
    # Fehlende Ergebnisse
    # --------------------------------------------------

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
            else "Es wurde noch keine aktuelle Prüfung durchgeführt."
        )
        return

    # --------------------------------------------------
    # Kennzahlen berechnen
    # --------------------------------------------------

    total = len(results)

    passed = int(
        (results["Vorprüfung"] == "Vorprüfung bestanden").sum()
    )

    failed = int(
        (results["Vorprüfung"] == "Vorprüfung nicht bestanden").sum()
    )

    unknown = total - passed - failed

    # --------------------------------------------------
    # Farbige Kennzahlkarten
    # --------------------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        kennzahl_karte(
            "Untersuchte Prüfungen",
            total,
            FARBEN["blau"]
        )

    with col2:
        kennzahl_karte(
            "Vorprüfung bestanden",
            passed,
            FARBEN["bestanden"]
        )

    with col3:
        kennzahl_karte(
            "Vorprüfung nicht bestanden",
            failed,
            FARBEN["nicht_bestanden"]
        )

    with col4:
        kennzahl_karte(
            "Vorprüfung nicht prüfbar",
            unknown,
            FARBEN["nicht_pruefbar"]
        )

    ergebnis_balken(total, passed, failed, unknown)

    # --------------------------------------------------
    # Ergebnistabelle
    # --------------------------------------------------

    with st.container(border=True):

        st.subheader("Detaillierte Prüfergebnisse")

        anzahl_bauteile = len(
            results[["Modell", "GlobalId"]].drop_duplicates()
        )

        st.caption(
            f"{anzahl_bauteile} unterschiedliche Bauteile; "
            "eine Zeile je Bauteil und Regel."
        )

        st.dataframe(
            results,
            hide_index=True
        )

    # --------------------------------------------------
    # Hinweise zur Normprüfung
    # --------------------------------------------------

    if "Normprüfung" in results:
        nicht_pruefbar = int(
            (results["Normprüfung"] == "Nicht prüfbar").sum()
        )

        st.caption(
            "Abschliessende Normprüfung nicht möglich: "
            f"{nicht_pruefbar} von {total} Prüfungen."
        )

    st.info(
        "Die Attributprüfungen verwenden Gesamtabmessungen. "
        "Nutzbare Abmessungen und Normkonformität "
        "sind damit nicht bestätigt."
    )


# ==================================================
# 04 | 3D-GEBÄUDEMODELL
# ==================================================

def display_model(ifc_paths, results, model_key):

    st.header("05 | 3D-Gebäudemodell")

    st.caption(
        "Räumliche Darstellung der Bauteile und ihrer Prüfergebnisse."
    )

    if not ifc_paths:
        st.info("Bitte zuerst IFC-Modelle importieren.")
        return

        # --------------------------------------------------
    # GESCHOSSE ZWISCHENSPEICHERN
    # --------------------------------------------------

    geschoss_cache = st.session_state.get("geschoss_cache")

    if (
        geschoss_cache is None
        or geschoss_cache["modell"] != model_key
    ):
        geschoss_cache = {
            "modell": model_key,
            "geschosse": get_storey_names(ifc_paths)
        }

        st.session_state["geschoss_cache"] = geschoss_cache

    storeys = geschoss_cache["geschosse"]

    left, right = st.columns([1, 4], gap="medium")

    # --------------------------------------------------
    # Einstellungen
    # --------------------------------------------------

    with left:
        with st.container(border=True):

            st.subheader("Einstellungen")

            st.markdown("**Geschosse**")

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
            st.markdown("**Darstellung**")

            show_building = st.checkbox(
                "Gebäude anzeigen",
                value=True,
                key=f"building_{model_key}"
            )

            # Legende

            st.divider()
            st.markdown("**Legende**")

            legende = [
                ("Vorprüfung bestanden", FARBEN["bestanden"]),
                ("Vorprüfung nicht bestanden", FARBEN["nicht_bestanden"]),
                ("Nicht prüfbar", FARBEN["nicht_pruefbar"]),
                ("Nicht geprüft", FARBEN["nicht_geprueft"])
            ]

            for text, farbe in legende:
                st.markdown(
                    f"""
<div style="
    display: flex;
    align-items: center;
    gap: 9px;
    margin-bottom: 8px;
    font-size: 14px;
">
    <span style="
        background-color: {farbe};
        width: 12px;
        height: 12px;
        border-radius: 3px;
        flex-shrink: 0;
    "></span>
    <span>{text}</span>
</div>
""",
                    unsafe_allow_html=True
                )

            st.caption(
                "Bei mehreren Regeln gilt: "
                "Rot vor Orange vor Grün. "
                "Alle Einzelresultate sind beim Bauteil "
                "und in der Tabelle sichtbar."
            )

    # --------------------------------------------------
    # Interaktiver 3D-Viewer
    # --------------------------------------------------

    with right:
        with st.container(border=True):

            st.subheader("Gebäudemodell")

            if floor == []:
                st.info("Bitte mindestens ein Geschoss auswählen.")
                return

            st.caption(
                "Gebäudemodell ohne Prüfergebnisse"
                if results.empty
                else "Gebäudemodell mit aktuellen Prüfergebnissen"
            )

                        # ------------------------------------------
            # 3D-MODELL ZWISCHENSPEICHERN
            # ------------------------------------------

            viewer_key = (
                model_key,
                show_building,
                None if floor is None else tuple(sorted(floor))
            )

            # Temporäre Dateipfade vereinheitlichen
            cache_results = results.copy()

            if not cache_results.empty:
                modell_index = {
                    str(path): i
                    for i, path in enumerate(ifc_paths)
                }

                cache_results["Modell"] = (
                    cache_results["Modell"]
                    .map(lambda p: modell_index[str(p)])
                )

            viewer_cache = st.session_state.get("viewer_cache")

            # Notwendigkeit einer Neuberechnung prüfen
            neu_berechnen = (
                viewer_cache is None
                or viewer_cache["key"] != viewer_key
                or not viewer_cache["results"].equals(cache_results)
            )

            if neu_berechnen:
                with st.spinner("3D-Gebäudemodell wird geladen..."):
                    fig, errors = create_3d_view(
                        ifc_paths,
                        results,
                        show_building=show_building,
                        selected_floor=floor
                    )

                st.session_state["viewer_cache"] = {
                    "key": viewer_key,
                    "results": cache_results,
                    "fig": fig,
                    "errors": errors
                }

                print("3D-Viewer: Neu berechnet")

            else:
                fig = viewer_cache["fig"]
                errors = viewer_cache["errors"]

                print("3D-Viewer: Zwischenspeicher verwendet")

            st.plotly_chart(fig)

            if errors:
                st.warning(
                    f"{len(errors)} Geometrien konnten "
                    "nicht dargestellt werden."
                )

                with st.expander("Details anzeigen"):
                    st.write(errors)


# ==================================================
# 05 | EXPORT
# ==================================================

def display_export(results):

    st.header("06 | Export")

    st.caption(
        "Prüfergebnisse zur Dokumentation und Weiterverarbeitung."
    )

    with st.container(border=True):

        if results.empty:
            st.info(
                "Sobald Prüfergebnisse vorhanden sind, "
                "können diese exportiert werden."
            )
            return

        left, right = st.columns([3, 2])

        with left:
            st.markdown("**Excel-Prüfprotokoll**")
            st.caption(
                f"{len(results)} Ergebniszeilen "
                "stehen zum Export bereit."
            )

        buffer = BytesIO()

        results.to_excel(
            buffer,
            index=False,
            sheet_name="Pruefergebnisse"
        )

        with right:
            st.download_button(
                "Prüfergebnisse als Excel herunterladen",
                buffer.getvalue(),
                file_name="Pruefergebnisse.xlsx",
                mime=(
                    "application/vnd.openxmlformats-"
                    "officedocument.spreadsheetml.sheet"
                )
            )


# ==================================================
# GEMEINSAMER DASHBOARD-ABLAUF
# ==================================================

def display_dashboard(
    ifc_paths,
    model_names=None,
    test_mode=False
):

    st.divider()

    standard_ids, personal, start = display_rules(bool(ifc_paths))

    results = pd.DataFrame()
    completed = False
    empty_rules = []
    model_key = "none"

    model_names = (
        list(model_names)
        if model_names is not None
        else [Path(p).name for p in ifc_paths]
    )

    # Doppelte Dateinamen unterscheiden

    if len(set(model_names)) != len(model_names):
        model_names = [
            f"{i + 1}_{name}"
            for i, name in enumerate(model_names)
        ]

    try:

        # --------------------------------------------------
        # Modell- und Regelauswahl identifizieren
        # --------------------------------------------------

        model_sig = (
            test_mode,
            tuple(
                (
                    name,
                    hashlib.sha256(
                        Path(path).read_bytes()
                    ).hexdigest()
                )
                for path, name in zip(ifc_paths, model_names)
            )
        )

        model_key = hashlib.sha256(
            repr(model_sig).encode()
        ).hexdigest()[:20]

        if ifc_paths and (standard_ids or personal):

            config = load_config()

            rules_hash = (
                hashlib.sha256(
                    Path(config["rules_path"]).read_bytes()
                ).hexdigest()
                if standard_ids
                else ""
            )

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

            # Alte Prüfergebnisse zurücksetzen

            if st.session_state.get("check_signature") != signature:
                st.session_state["check_results"] = None
                st.session_state["check_signature"] = signature

            # --------------------------------------------------
            # Neue Prüfung starten
            # --------------------------------------------------

            if start:

                st.session_state["check_results"] = None

                with st.spinner("IFC-Modelle werden geprüft..."):

                    frames = []

                    # Vordefinierte Prüfregeln laden

                    if standard_ids:

                        rules = load_rules(config["rules_path"])

                        selected = rules[
                            rules["ID"].isin(standard_ids)
                        ].copy()

                        missing = set(standard_ids) - set(selected["ID"])

                        if missing:
                            raise ValueError(
                                f"Prüfregeln fehlen: {missing}"
                            )

                        frames.append(selected)

                    # Persönliche Regeln übernehmen

                    if personal:
                        frames.append(pd.DataFrame(personal))

                    selected_rules = pd.concat(
                        frames,
                        ignore_index=True,
                        sort=False
                    )

                    # Zentrale Prüfsteuerung aufrufen

                    new_results = run_checks(
                        ifc_paths,
                        selected_rules
                    )

                    # Modellnamen zuordnen

                    if not new_results.empty:

                        path_to_name = {
                            str(Path(p).resolve()): name
                            for p, name in zip(ifc_paths, model_names)
                        }

                        new_results["Modell"] = new_results["Modell"].map(
                            lambda p: path_to_name.get(
                                str(Path(p).resolve())
                            )
                        )

                        if new_results["Modell"].isna().any():
                            raise ValueError(
                                "Modellzuordnung fehlgeschlagen."
                            )

                    st.session_state["check_results"] = new_results

            # --------------------------------------------------
            # Gespeicherte Prüfergebnisse übernehmen
            # --------------------------------------------------

            saved = st.session_state.get("check_results")

            if saved is not None:

                results = saved.copy()
                completed = True

                selected_ids = standard_ids + [
                    r["ID"] for r in personal
                ]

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
                    f"Prüflauf abgeschlossen: {len(results)} Ergebnisse."
                )

        else:
            st.session_state["check_results"] = None
            st.session_state["check_signature"] = None

    except Exception as error:

        st.session_state["check_results"] = None
        results = pd.DataFrame()
        completed = False

        st.error(f"Fehler bei der Prüfberechnung: {error}")

    # --------------------------------------------------
    # Prüfergebnisse anzeigen
    # --------------------------------------------------

    st.divider()
    display_results(results, completed, empty_rules)

    # --------------------------------------------------
    # Modellzuordnung für den 3D-Viewer
    # --------------------------------------------------

    viewer_results = results.copy()

    if not viewer_results.empty:
        viewer_results["Modell"] = viewer_results["Modell"].map(
            dict(zip(model_names, ifc_paths))
        )

    # --------------------------------------------------
    # Gebäudemodell anzeigen
    # --------------------------------------------------

    st.divider()

    try:
        display_model(
            ifc_paths,
            viewer_results,
            model_key
        )

    except Exception as error:
        st.error(f"Fehler bei der Modelldarstellung: {error}")

    # --------------------------------------------------
    # Ergebnisse exportieren
    # --------------------------------------------------

    st.divider()
    display_export(results)


# ==================================================
# 01 | IFC-IMPORT
# ==================================================

st.header("01 | IFC-Import")

st.caption(
    "Gebäudemodelle als Datengrundlage für die Prüfung auswählen."
)

with st.container(border=True):

    st.subheader("Datengrundlage")

    mode = st.radio(
        "IFC-Modelle auswählen",
        [
            "Eigene IFC-Dateien hochladen",
            "Bisheriges Testmodell verwenden"
        ]
    )

    # --------------------------------------------------
    # Eigene IFC-Dateien hochladen
    # --------------------------------------------------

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

        else:
            st.success(
                f"{len(uploaded)} IFC-Datei(en) hochgeladen."
            )

            st.dataframe(
                pd.DataFrame([
                    {
                        "Dateiname": f.name,
                        "Dateigrösse (MB)": round(f.size / 1024**2, 2)
                    }
                    for f in uploaded
                ]),
                hide_index=True
            )

    # --------------------------------------------------
    # Bestehendes Testmodell verwenden
    # --------------------------------------------------

    else:

        config = load_config()

        alle_pfade = list(dict.fromkeys(
            config["ifc_paths"]
            + config.get("korridor_ifc_paths", [])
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

        if paths:
            st.success(
                f"{len(paths)} IFC-Testmodelle verfügbar."
            )
        else:
            st.warning("Keine IFC-Testmodelle verfügbar.")

        st.dataframe(
            pd.DataFrame({
                "IFC-Dateien": [
                    Path(p).name for p in paths
                ]
            }),
            hide_index=True
        )


# ==================================================
# DASHBOARD AUSFÜHREN
# ==================================================

if mode == "Eigene IFC-Dateien hochladen":

    if not uploaded:
        display_dashboard([])

    else:

        # Temporäre IFC-Dateien erstellen

        with tempfile.TemporaryDirectory() as tmp:

            paths = []

            for i, f in enumerate(uploaded, start=1):

                path = Path(tmp) / f"modell_{i}.ifc"
                path.write_bytes(f.getvalue())

                paths.append(str(path))

            display_dashboard(
                paths,
                model_names=[f.name for f in uploaded]
            )

else:

    display_dashboard(
        paths,
        test_mode=True
    )


# ==================================================
# FUSSBEREICH
# ==================================================

st.divider()

st.markdown(
    """
<div style="
    text-align: center;
    color: #647789;
    font-size: 12px;
    padding: 16px;
">
    IFC BARRIEREFREI CHECKER · DIGITAL CONSTRUCTION
    <br>
    Automatisierte Vorprüfung · Entwicklungsprojekt
</div>
""",
    unsafe_allow_html=True
)
