# Vergleich zwischen IFC-Istwerten und Sollwerten aus der Regeldatenbank
# R001 - Vorprüfung der Türbreite
def check_door_width(door_data, rules):
    results = []
    rule = rules.loc[rules["ID"] == "R001"].iloc[0]
    limit = float(rule["Grenzwert"])
    if rule["Aktiv"] != "Ja":
        return results
    if rule["Operator"] != ">=" or rule["Einheit"] != "m":
        raise ValueError("Prüfregel R001 kontrollieren")
    for door in door_data:
        width = door["Gesamtbreite"]
        if width is None:
            status = "Nicht prüfbar"
        elif width >= limit:
            status = "Vorprüfung bestanden"
        else:
            status = "Vorprüfung nicht bestanden"
        results.append(
            {
                "Regel": "R001",
                "Modell": door["Modell"],
                "Bauteil": door["Name"],
                "GlobalId": door["GlobalId"],
                "Geschoss": door["Geschoss"],
                "X": door["X"],
                "Y": door["Y"],
                "Z": door["Z"],
                "Sollwert": limit,
                "Gesamtbreite": width,
                "Einheit": "m",
                "Vorprüfung": status,
                "Normprüfung": "Nicht prüfbar",
            }
        )
    return results
