# checker_korridor.py
# Vergleich zwischen IFC-Istwerten und Sollwerten aus der Regeldatenbank
# R002 - Vorprüfung der nutzbaren Korridorbreite
# R003 - Vorprüfung der Korridorhöhe


def _lade_regel(rules, regel_id):
    """Holt den Grenzwert einer Regel. Gibt None zurück, wenn die Regel nicht aktiv ist."""
    rule = rules.loc[rules["ID"] == regel_id].iloc[0]

    if rule["Aktiv"] != "Ja":
        return None

    if rule["Operator"] != ">=" or rule["Einheit"] != "m":
        raise ValueError(f"Prüfregel {regel_id} kontrollieren")

    return float(rule["Grenzwert"])


def _ergebnis(regel_id, raum, limit, istwert, status, hinweis):
    """Baut eine Ergebniszeile im selben Aufbau wie die Türprüfung."""
    return {
        "Regel": regel_id,
        "Modell": raum["Modell"],
        "Bauteil": raum["Name"],
        "GlobalId": raum["GlobalId"],
        "Geschoss": raum["Geschoss"],
        "X": raum["X"],
        "Y": raum["Y"],
        "Z": raum["Z"],
        "Sollwert": limit,
        "Istwert": istwert,
        "Einheit": "m",
        "Einstufung": raum["Einstufung"],
        "Hinweis": hinweis,
        "Vorprüfung": status,
        "Normprüfung": "Nicht prüfbar",
    }


def check_corridor_width(corridor_data, rules):
    """R002: nutzbare Breite (mittlere Breite) und Engstellen."""
    limit = _lade_regel(rules, "R002")
    if limit is None:
        return []

    results = []
    for raum in corridor_data:
        breite = raum["Breite"]
        engstellen = raum.get("Engstellen") or 0
        hinweis = ""

        if breite is None:
            status = "Nicht prüfbar"
        elif engstellen > 0:
            status = "Vorprüfung nicht bestanden"
            hinweis = f"{engstellen} Engstelle(n) unter {limit:.2f} m"
        elif breite >= limit:
            status = "Vorprüfung bestanden"
        else:
            status = "Vorprüfung nicht bestanden"
            hinweis = "mittlere Breite unter Sollwert"

        results.append(_ergebnis("R002", raum, limit, breite, status, hinweis))
    return results


def check_corridor_height(corridor_data, rules):
    """R003: Höhe des Raums (Näherung, noch nicht die freie Durchgangshöhe)."""
    limit = _lade_regel(rules, "R003")
    if limit is None:
        return []

    results = []
    for raum in corridor_data:
        hoehe = raum["Hoehe"]
        hinweis = ""

        if hoehe is None:
            status = "Nicht prüfbar"
        elif hoehe >= limit:
            status = "Vorprüfung bestanden"
        else:
            status = "Vorprüfung nicht bestanden"
            hinweis = "Höhe unter Sollwert"

        results.append(_ergebnis("R003", raum, limit, hoehe, status, hinweis))
    return results


if __name__ == "__main__":
    # Schneller Test mit erfundenen Daten (ohne IFC)
    import pandas as pd

    rules = pd.read_excel(
        "02_pruefregeln/pruefregeln.xlsx", sheet_name="Pruefregeln", header=3
    )

    basis = {"Modell": "Test.ifc", "GlobalId": "x", "Geschoss": "EG",
             "X": 0, "Y": 0, "Z": 0, "Einstufung": "GANG"}
    test = [
        {**basis, "Name": "Test 1 gut", "Breite": 2.5, "Engstellen": 0, "Hoehe": 2.8},
        {**basis, "Name": "Test 2 zu schmal", "Breite": 1.0, "Engstellen": 0, "Hoehe": 2.0},
        {**basis, "Name": "Test 3 Engstelle", "Breite": 1.4, "Engstellen": 1, "Hoehe": 2.4},
        {**basis, "Name": "Test 4 ohne Daten", "Breite": None, "Engstellen": None, "Hoehe": None},
    ]

    alle = check_corridor_width(test, rules) + check_corridor_height(test, rules)
    for r in alle:
        print(r["Regel"], "|", r["Bauteil"], "|", r["Istwert"], "|",
              r["Vorprüfung"], "|", r["Hinweis"])
        