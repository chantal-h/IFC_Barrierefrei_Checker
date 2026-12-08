import streamlit as st
import pandas as pd
from pathlib import Path

from config import load_config
from viewer_3d import create_3d_view


# Einstellungen des Dashboards
st.set_page_config(
    page_title="IFC Barrierefrei Checker",
    layout="wide"
)

st.title("IFC Barrierefrei Checker")

st.caption("Automatisierte Prüfung gemäss SIA 500")


# Prüfergebnisse einlesen
config = load_config()

output_path = Path(config["output_path"])

if not output_path.exists():
    st.error("Bitte zuerst python main.py ausführen.")
    st.stop()

results = pd.read_excel(output_path)


# Ergebnisse zusammenfassen
total = len(results)

passed = (
    results["Vorprüfung"] == "Vorprüfung bestanden"
).sum()

failed = (
    results["Vorprüfung"] == "Vorprüfung nicht bestanden"
).sum()

unknown = total - passed - failed


# Kennzahlen darstellen
col1, col2, col3, col4 = st.columns(4)

col1.metric("Untersucht", total)
col2.metric("Bestanden", int(passed))
col3.metric("Nicht bestanden", int(failed))
col4.metric("Nicht prüfbar / offen", int(unknown))


# Ergebnistabelle
st.subheader("Prüfergebnisse")

st.dataframe(results, hide_index=True)

# Interaktiver 3D-Viewer
st.subheader("3D-Modell – Türprüfung R001")

st.markdown(
    "🟢 Vorprüfung bestanden | "
    "🔴 Vorprüfung nicht bestanden | "
    "🟠 Nicht prüfbar | "
    "⚪ Nicht geprüft"
)

show_building = st.checkbox(
    "Gesamtes Gebäudemodell anzeigen",
    value=True
)

with st.spinner("3D-Modell wird geladen..."):

    fig, geometry_errors = create_3d_view(
        config["ifc_paths"],
        results,
        show_building
    )

st.plotly_chart(fig)

if geometry_errors:
    st.warning(
        f"{len(geometry_errors)} Türgeometrien "
        "konnten nicht dargestellt werden."
    )

    st.write(geometry_errors)

# Hinweis zur Aussagekraft
st.info(
    "Die aktuelle Türprüfung basiert auf der Gesamtbreite. "
    "Die nutzbare Durchgangsbreite ist noch nicht bestätigt."
)