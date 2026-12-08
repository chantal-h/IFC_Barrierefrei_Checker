
import streamlit as st
import sqlite3
import math

from konfiguration import load_config
from regeldatenbank.standardregeln import load_rules

from regeldatenbank.speicher import (
    regel_speichern,
    regeln_laden,
    BAUTEILE,
    MESSGROESSEN,
    OPERATOREN,
    EINHEITEN
)

from regeldatenbank.pruefkatalog import (
    pruefbereiche_laden,
    pruefkriterien_laden,
    pruefdefinition_laden
)


# ==========================================
# 1. PERSÖNLICHE REGELDATENBANK
# ==========================================

def display_saved_rules():

    st.subheader("Meine Regeldatenbank")

    message = st.session_state.pop(
        "regel_speicher_meldung",
        None
    )

    if message:
        st.success(message)

    try:

        regeln = regeln_laden()

    except (OSError, sqlite3.Error) as error:

        st.error(
            f"Regeldatenbank konnte nicht "
            f"geladen werden: {error}"
        )

        return []

    if not regeln:

        st.info(
            "Noch keine persönlichen "
            "Prüfregeln gespeichert."
        )

        return []

    bauteile = {
        v: k for k, v in BAUTEILE.items()
    }

    groessen = {
        v: k for k, v in MESSGROESSEN.items()
    }

    ops = {
        v: k for k, v in OPERATOREN.items()
    }

    selected = []

    for regel in regeln:

        rid = regel["ID"]

        bauteil = bauteile.get(
            regel["IFC_Klasse"],
            regel["IFC_Klasse"]
        )

        messgroesse = groessen.get(
            regel["Eigenschaft"],
            regel["Eigenschaft"]
        )

        op = ops.get(
            regel["Operator"],
            regel["Operator"]
        )

        desc = (
            f"{bauteil} – {messgroesse} "
            f"{op} {regel['Grenzwert']:g} "
            f"{regel['Einheit']}"
        )

        supported = (

            (
                regel["IFC_Klasse"] in (
                    "IfcDoor",
                    "IfcWindow"
                )

                and regel["Eigenschaft"] in (
                    "OverallWidth",
                    "OverallHeight"
                )

                and regel["Prüfmethode"] in {
                    "door_overall_width",
                    "ifc_attribute"
                }

                and regel["Einheit"] in (
                    "m", "cm", "mm"
                )
            )

            or

            (
                regel["IFC_Klasse"] == "IfcSpace"

                and regel["Eigenschaft"]
                == "NetFloorArea"

                and regel["Prüfmethode"]
                == "sanitaer_nutzflaeche"

                and regel["Einheit"] == "m²"
            )
        )

        supported = (
            supported
            and regel["Operator"]
            in OPERATOREN.values()
        )

        active = st.checkbox(
            f"{rid} – {regel['Prüfbezeichnung']}",
            key=f"personal_rule_{rid}",
            disabled=not supported
        )

        if active and supported:

            selected.append(regel)

        st.caption(
            desc if supported
            else desc + " · Noch nicht ausführbar"
        )

    st.caption(
        f"{len(regeln)} persönliche "
        "Regel(n) gespeichert."
    )

    return selected


# ==========================================
# 2. GEMEINSAMES REGELFORMULAR
# ==========================================

def regel_formular(
    definition,
    formular_id,
    default_name="",
    default_limit=1.0,
    default_operator="≥",
    default_unit=None
):

    einheiten = definition["einheiten"]

    operatoren = list(OPERATOREN.keys())

    operator_index = (

        operatoren.index(default_operator)

        if default_operator in operatoren

        else 0
    )

    unit_index = (

        einheiten.index(default_unit)

        if default_unit in einheiten

        else 0
    )

    with st.form(f"regel_form_{formular_id}"):

        name = st.text_input(

            "Regelbezeichnung",

            value=default_name
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            op = st.selectbox(

                "Operator",

                operatoren,

                index=operator_index
            )

        with col2:

            limit = st.number_input(

                "Grenzwert",

                min_value=0.001,

                value=float(default_limit),

                step=0.01,

                format="%.3f"
            )

        with col3:

            unit = st.selectbox(

                "Einheit",

                einheiten,

                index=unit_index
            )

        st.caption(
            "Individuelle Projektanforderung. "
            "Eine bestandene Vorprüfung bestätigt "
            "nicht automatisch die SIA 500."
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

                ifc_klasse=definition["ifc_klasse"],

                eigenschaft=definition["eigenschaft"],

                operator=OPERATOREN[op],

                einheit=unit
            )

            st.session_state[
                "regel_speicher_meldung"
            ] = (
                f"Regel {rid} wurde "
                "erfolgreich gespeichert."
            )

            st.rerun()

        except (
            ValueError,
            OSError,
            sqlite3.Error
        ) as error:

            st.error(str(error))


# ==========================================
# 3. VORDEFINIERTE REGEL ÜBERNEHMEN
# ==========================================

def display_rule_template():

    st.selectbox(

        "Vordefinierte Regel als Vorlage",

        ["R001 – Türbreite"]
    )

    # Aktuellen Grenzwert aus der
    # bestehenden Excel-Regeldatenbank laden

    try:

        config = load_config()

        rules = load_rules(
            config["rules_path"]
        )

        matches = rules[
            rules["ID"] == "R001"
        ]

        if len(matches) != 1:

            raise ValueError(
                "R001 muss genau einmal "
                "in der Regeldatenbank vorkommen."
            )

        standard = matches.iloc[0]

        grenzwert = float(
            standard["Grenzwert"]
        )

        operator = str(
            standard["Operator"]
        ).strip()

        einheit = str(
            standard["Einheit"]
        ).strip()

        if (
            not math.isfinite(grenzwert)
            or grenzwert < 0.001
        ):

            raise ValueError(
                "Ungültiger Grenzwert in R001."
            )

        if einheit not in EINHEITEN:

            raise ValueError(
                "Nicht unterstützte Einheit."
            )

        ops = {
            v: k for k, v in OPERATOREN.items()
        }

        if operator not in ops:

            raise ValueError(
                "Nicht unterstützter Operator."
            )

    except Exception as error:

        st.error(
            f"Regelvorlage konnte nicht "
            f"geladen werden: {error}"
        )

        return

    st.info(
        f"Originalregel R001: Türgesamtbreite "
        f"{ops[operator]} "
        f"{grenzwert:g} {einheit}"
    )

    definition = pruefdefinition_laden(

        "Türen und Durchgänge",

        "Gesamtbreite"
    )

    regel_formular(

        definition=definition,

        formular_id="vorlage_R001",

        default_name="Individuelle Türbreite",

        default_limit=grenzwert,

        default_operator=ops[operator],

        default_unit=einheit
    )

    st.caption(
        "Die ursprüngliche Regel wird nicht verändert. "
        "Pascales Korridorregeln werden später "
        "ebenfalls als Vorlagen ergänzt."
    )


# ==========================================
# 4. NEUE REGEL NACH PRÜFBEREICH
# ==========================================

def display_new_rule():

    bereich = st.selectbox(

        "Prüfbereich",

        pruefbereiche_laden()
    )

    kriterium = st.selectbox(

        "Prüfkriterium",

        pruefkriterien_laden(bereich),

        key=f"kriterium_{bereich}"
    )

    definition = pruefdefinition_laden(

        bereich,

        kriterium
    )

    # Prüfen, ob die Methode verfügbar ist

    if not definition["verfuegbar"]:

        st.info(
            "Diese Prüfmethode wird noch entwickelt "
            "und ist momentan nicht ausführbar."
        )

        if bereich == "Korridore und Verkehrsflächen":

            st.caption(
                "Entwicklung durch Pascale."
            )

        elif bereich == "Sanitärräume und Nasszellen":

            st.caption(
                "Die Nutzflächenprüfung "
                "wird als Nächstes entwickelt."
            )

        return

    st.success(
        "Prüfmethode verfügbar."
    )

    regel_formular(

        definition=definition,

        formular_id=f"{bereich}_{kriterium}",

        default_name=f"Individuelle {kriterium}",

        default_operator=definition["operator"],

        default_limit=1.0
    )


# ==========================================
# 5. ZENTRALE REGELERSTELLUNG
# ==========================================

def display_rule_editor():

    modus = st.radio(

        "Art der Regelerstellung",

        [

            "Vordefinierte Regel anpassen",

            "Neue Regel erstellen"

        ]
    )

    if modus == "Vordefinierte Regel anpassen":

        display_rule_template()

    else:

        display_new_rule()
