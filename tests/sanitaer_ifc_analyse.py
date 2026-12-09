# ==================================================
# 1. IMPORTE
# ==================================================

import ifcopenshell.geom
import pandas as pd
from pathlib import Path

from konfiguration import load_config
from ifc_daten.bauteildaten import load_ifc_models, geschoss
from ifc_daten.raumgeometrie import raum_form

from pruefmethoden.sanitaerraeume import (
    ist_sanitaerraum,
    get_net_floor_area,
    rechteck_abmessungen
)


# ==================================================
# 2. IFC-RAUMDATEN ANALYSIEREN
# ==================================================

def analyse_raeume(models, ifc_paths):
    settings = ifcopenshell.geom.settings()
    settings.set("use-world-coords", True)

    ergebnisse = []

    for model, path in zip(models, ifc_paths):
        for raum in model.by_type("IfcSpace"):

            # Raumfläche aus IFC-Mengenangaben
            flaeche, quelle = get_net_floor_area(model, raum)

            # Geometrische Raumabmessungen
            breite = None
            laenge = None
            geometrieflaeche = None
            hinweis = ""

            try:
                form = raum_form(raum, settings)

                if form is not None:
                    grundriss, zmin, zmax = form
                    geometrieflaeche = grundriss.area

                    abmessungen = rechteck_abmessungen(grundriss)

                    if abmessungen is not None:
                        breite, laenge = abmessungen
                        hinweis = "Annaehernd rechteckig"
                    else:
                        hinweis = "Nicht rechteckig oder ungueltig"

                else:
                    hinweis = "Keine Raumgeometrie"

            except Exception as error:
                hinweis = f"Geometriefehler: {error}"

            # Ergebnisse zusammenstellen
            ergebnisse.append({
                "Modell": Path(path).name,
                "Raumnummer": raum.Name,
                "Raumname": raum.LongName,
                "GlobalId": raum.GlobalId,
                "Geschoss": geschoss(raum),
                "Sanitaerkandidat": ist_sanitaerraum(raum),
                "Netto-Bodenflaeche m2": flaeche,
                "Geometrieflaeche m2": geometrieflaeche,
                "Breite m": breite,
                "Laenge m": laenge,
                "Flaechenquelle": quelle,
                "Geometriehinweis": hinweis
            })

    return pd.DataFrame(ergebnisse)


# ==================================================
# 3. ANALYSE STARTEN
# ==================================================

if __name__ == "__main__":
    config = load_config()
    ifc_paths = config["ifc_paths"]

    models = load_ifc_models(ifc_paths)
    daten = analyse_raeume(models, ifc_paths)

    if daten.empty:
        print("Keine IFC-Raeume gefunden.")
    else:
        print("\nIFC-RAUMANALYSE")
        print(daten.to_string(index=False))

        # Zusammenfassung
        print("\nZUSAMMENFASSUNG")
        print("Raeume insgesamt:", len(daten))

        print(
            "Moegliche Sanitaerraeume:",
            daten["Sanitaerkandidat"].sum()
        )

        print(
            "Raeume mit Netto-Bodenflaeche:",
            daten["Netto-Bodenflaeche m2"].notna().sum()
        )

        print(
            "Raeume mit bestimmbaren Abmessungen:",
            daten["Breite m"].notna().sum()
        )

        # Excel-Export fuer die Datenkontrolle
        ordner = Path("03_ergebnisse")
        ordner.mkdir(exist_ok=True)

        output = ordner / "sanitaer_ifc_analyse.xlsx"

        daten.to_excel(output, index=False)

        print(f"\nExcel-Datei erstellt: {output}")
        