
"""Auswahl und Erstellung persönlicher Regeln im Dashboard."""

import sqlite3
import streamlit as st

from regeldatenbank.speicher import (
    regel_speichern,
    regeln_laden,
    BAUTEILE,
    MESSGROESSEN,
    OPERATOREN,
    EINHEITEN
)


def display_saved_rules():

    st.subheader("Meine Regeldatenbank")

    message = st.session_state.pop(
        "regel_speicher_meldung", None
    )

    if message:
        st.success(message)

    try:
        regeln = regeln_laden()

    except (OSError, sqlite3.Error) as error:
        st.error(
            f"Regeldatenbank konnte nicht geladen werden: {error}"
        )
        return []

    if not regeln:
        st.info(
            "Noch keine persönlichen Prüfregeln gespeichert."
        )
        return []

    bauteile = {v: k for k, v in BAUTEILE.items()}
    groessen = {v: k for k, v in MESSGROESSEN.items()}
    ops = {v: k for k, v in OPERATOREN.items()}

    selected = []

    for regel in regeln:

        rid = regel["ID"]

        desc = (
            f"{bauteile.get(regel['IFC_Klasse'], regel['IFC_Klasse'])} – "
            f"{groessen.get(regel['Eigenschaft'], regel['Eigenschaft'])} "
            f"{ops.get(regel['Operator'], regel['Operator'])} "
            f"{regel['Grenzwert']:g} {regel['Einheit']}"
        )

        supported = (
            regel["IFC_Klasse"] in BAUTEILE.values()
            and regel["Eigenschaft"] in MESSGROESSEN.values()
            and regel["Prüfmethode"] in {
                "door_overall_width",
                "ifc_attribute"
            }
            and regel["Operator"] in OPERATOREN.values()
            and regel["Einheit"] in EINHEITEN
        )

        if st.checkbox(
            f"{rid} – {regel['Prüfbezeichnung']}",
            key=f"personal_rule_{rid}",
            disabled=not supported
        ) and supported:

            selected.append(regel)

        st.caption(
            desc if supported
            else desc + " · Noch nicht ausführbar"
        )

    st.caption(
        f"{len(regeln)} persönliche Regel(n) gespeichert."
    )

    return selected


# Themenbezogene Vorlagen
# Keine automatisch festgelegten SIA-Grenzwerte

VORLAGEN = {
    "Türen und Durchgänge – Gesamtbreite":
        ("IfcDoor", "OverallWidth"),

    "Türen und Durchgänge – Gesamthöhe":
        ("IfcDoor", "OverallHeight"),

    "Weitere Bauteile – Fensterbreite":
        ("IfcWindow", "OverallWidth"),

    "Weitere Bauteile – Fensterhöhe":
        ("IfcWindow", "OverallHeight"),
}


def display_rule_editor():

    vorlage = st.selectbox(
        "Prüfbereich / Prüfkriterium",
        list(VORLAGEN)
    )

    klasse, eigenschaft = VORLAGEN[vorlage]

    with st.form(
        f"new_rule_form_{klasse}_{eigenschaft}",
        clear_on_submit=False
    ):

        name = st.text_input(
            "Regelbezeichnung",
            placeholder="z. B. Erweiterte Türbreite"
        )

        c1, c2, c3 = st.columns(3)

        with c1:

            op = st.selectbox(
                "Operator",
                list(OPERATOREN)
            )

        with c2:

            limit = st.number_input(
                "Grenzwert",
                min_value=0.001,
                value=1.0,
                step=0.01,
                format="%.3f"
            )

        with c3:

            unit = st.selectbox(
                "Einheit",
                EINHEITEN
            )

        st.caption(
            "Grenzwert frei festlegen. "
            "Keine bestätigte Normanforderung. "
            "Gesamtabmessungen sind nicht gleich "
            "nutzbare Abmessungen."
        )

        speichern = st.form_submit_button(
            "In Regeldatenbank speichern",
            type="primary"
        )

    if speichern:

        try:

            rid = regel_speichern(
                bezeichnung=name,
                grenzwert=limit,
                ifc_klasse=klasse,
                eigenschaft=eigenschaft,
                operator=OPERATOREN[op],
                einheit=unit
            )

            st.session_state[
                "regel_speicher_meldung"
            ] = (
                f"Regel {rid} wurde erfolgreich gespeichert."
            )

            st.rerun()

        except (ValueError, OSError, sqlite3.Error) as error:

            st.error(str(error))

    with st.expander("Weitere Prüfbereiche – geplant"):

        st.markdown(
            "**Korridore:** Breite und Höhe (Pascale)\n\n"
            "**Türen:** lichte Breite, Schwellen, "
            "Manövrierflächen\n\n"
            "**Rampen:** Gefälle, nutzbare Breite, "
            "Podeste\n\n"
            "**Aufzüge:** Kabinenmasse, Türlichtbreite, "
            "Vorfläche\n\n"
            "**Sanitärräume:** freie Bewegungs- "
            "und Transferflächen"
        )

        st.caption(
            "Diese Kriterien werden erst auswählbar, "
            "wenn ihre Messmethoden entwickelt "
            "und getestet sind."
        )
