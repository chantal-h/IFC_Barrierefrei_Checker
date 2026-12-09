# ==================================================
# IMPORTE
# ==================================================
from pruefmethoden.korridore import check_corridor_width, check_corridor_height

if __name__ == "__main__":
    # Schneller Test mit erfundenen Daten (ohne IFC)
    import pandas as pd

    rules = pd.read_excel("02_pruefregeln/pruefregeln.xlsx", sheet_name="Pruefregeln", header=3)
    basis = {
        "Modell": "Test.ifc",
        "GlobalId": "x",
        "Geschoss": "EG",
        "X": 0,
        "Y": 0,
        "Z": 0,
        "Einstufung": "GANG",
    }
    test = [
        {**basis, "Name": "Test 1 gut", "Breite": 2.5, "Engstellen": 0, "Hoehe": 2.8},
        {**basis, "Name": "Test 2 zu schmal", "Breite": 1.0, "Engstellen": 0, "Hoehe": 2.0},
        {**basis, "Name": "Test 3 Engstelle", "Breite": 1.4, "Engstellen": 1, "Hoehe": 2.4},
        {**basis, "Name": "Test 4 ohne Daten", "Breite": None, "Engstellen": None, "Hoehe": None},
    ]
    alle = check_corridor_width(test, rules) + check_corridor_height(test, rules)
    for r in alle:
        print(
            r["Regel"],
            "|",
            r["Bauteil"],
            "|",
            r["Istwert"],
            "|",
            r["Vorprüfung"],
            "|",
            r["Hinweis"],
        )
