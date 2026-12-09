# ==================================================
# IMPORTE
# ==================================================
import sqlite3
import math
from pathlib import Path
from contextlib import closing

# ==========================================
# SPEICHERORT DER DATENBANK
# ==========================================
DATABASE_PATH = Path.home() / ".ifc_barrierefrei_checker" / "regeldatenbank.db"

# ==========================================
# VERFÜGBARE REGELEINSTELLUNGEN
# ==========================================
BAUTEILE = {"Tür": "IfcDoor", "Fenster": "IfcWindow", "Sanitärraum": "IfcSpace"}
MESSGROESSEN = {
    "Gesamtbreite": "OverallWidth",
    "Gesamthöhe": "OverallHeight",
    "Netto-Bodenfläche": "NetFloorArea",
}
OPERATOREN = {"≥": ">=", "≤": "<=", ">": ">", "<": "<", "=": "=="}
EINHEITEN = ["m", "cm", "mm", "m²"]


# ==========================================
# 1. DATENBANK ERSTELLEN
# ==========================================
def datenbank_erstellen():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATABASE_PATH)) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pruefregeln (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                bezeichnung TEXT NOT NULL
                    COLLATE NOCASE UNIQUE,

                ifc_klasse TEXT NOT NULL,

                pruefmethode TEXT NOT NULL,

                eigenschaft TEXT NOT NULL,

                operator TEXT NOT NULL,

                grenzwert REAL NOT NULL,

                einheit TEXT NOT NULL
            )
        """)


# ==========================================
# 2. NEUE REGEL SPEICHERN
# ==========================================
def regel_speichern(
    bezeichnung,
    grenzwert,
    ifc_klasse="IfcDoor",
    eigenschaft="OverallWidth",
    operator=">=",
    einheit="m",
):
    datenbank_erstellen()
    bezeichnung = bezeichnung.strip()
    grenzwert = float(grenzwert)

    # Eingaben kontrollieren
    if not bezeichnung:
        raise ValueError("Bitte eine Regelbezeichnung eingeben.")
    if not math.isfinite(grenzwert) or grenzwert <= 0:
        raise ValueError("Der Grenzwert muss grösser als 0 sein.")
    if ifc_klasse not in BAUTEILE.values():
        raise ValueError("Ungültige IFC-Klasse.")
    if eigenschaft not in MESSGROESSEN.values():
        raise ValueError("Ungültige Messgrösse.")
    if operator not in OPERATOREN.values():
        raise ValueError("Ungültiger Operator.")
    if einheit not in EINHEITEN:
        raise ValueError("Ungültige Einheit.")

    # Prüfmethode zuordnen
    if ifc_klasse == "IfcSpace":
        if eigenschaft != "NetFloorArea" or einheit != "m²":
            raise ValueError("Ungültige Flächenregel.")
        pruefmethode = "sanitaer_nutzflaeche"
    elif eigenschaft not in ("OverallWidth", "OverallHeight") or einheit not in ("m", "cm", "mm"):
        raise ValueError("Ungültige Längenregel.")
    elif ifc_klasse == "IfcDoor" and eigenschaft == "OverallWidth":
        pruefmethode = "door_overall_width"
    else:
        pruefmethode = "ifc_attribute"

    # Regel speichern
    try:
        with closing(sqlite3.connect(DATABASE_PATH)) as conn, conn:
            cursor = conn.execute(
                """
                INSERT INTO pruefregeln (

                    bezeichnung,
                    ifc_klasse,
                    pruefmethode,
                    eigenschaft,
                    operator,
                    grenzwert,
                    einheit

                )

                VALUES (?, ?, ?, ?, ?, ?, ?)

            """,
                (bezeichnung, ifc_klasse, pruefmethode, eigenschaft, operator, grenzwert, einheit),
            )
            return f"E{cursor.lastrowid:03d}"
    except sqlite3.IntegrityError as error:
        raise ValueError("Eine Regel mit dieser Bezeichnung " "existiert bereits.") from error


# ==========================================
# 3. GESPEICHERTE REGELN AUSLESEN
# ==========================================
def regeln_laden():
    datenbank_erstellen()
    with closing(sqlite3.connect(DATABASE_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT *
            FROM pruefregeln
            ORDER BY id
        """).fetchall()
    regeln = []
    for row in rows:
        regeln.append(
            {
                "ID": f"E{row['id']:03d}",
                "Prüfbezeichnung": row["bezeichnung"],
                "IFC_Klasse": row["ifc_klasse"],
                "Prüfmethode": row["pruefmethode"],
                "Eigenschaft": row["eigenschaft"],
                "Operator": row["operator"],
                "Grenzwert": row["grenzwert"],
                "Einheit": row["einheit"],
            }
        )
    return regeln


# ==========================================
# 4. GESPEICHERTE REGEL LÖSCHEN
# ==========================================

def regel_loeschen(regel_id):
    datenbank_erstellen()

    # Ausschliesslich persönliche Regeln zulassen
    if (
        not isinstance(regel_id, str)
        or not regel_id.startswith("E")
        or not regel_id[1:].isascii()
        or not regel_id[1:].isdigit()
    ):
        raise ValueError("Ungültige persönliche Regel-ID.")

    # Beispiel: E005 wird zu Datenbank-ID 5
    db_id = int(regel_id[1:])

    # Ausgewählte Regel aus der Datenbank löschen
    with closing(sqlite3.connect(DATABASE_PATH)) as conn, conn:
        cursor = conn.execute(
            "DELETE FROM pruefregeln WHERE id = ?",
            (db_id,)
        )

        if cursor.rowcount != 1:
            raise ValueError("Die Regel wurde nicht gefunden.")

    return True